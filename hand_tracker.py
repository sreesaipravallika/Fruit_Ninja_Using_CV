import threading
import time
from collections import deque

import cv2
import mediapipe as mp
import numpy as np

from settings import (SMOOTHING, LOST_GRACE, DETECT_W, DETECT_H, MAX_HANDS,
                      PREDICT_TIME, PREDICT_MIN_SPEED, MATCH_DIST_FRACTION,
                      FIST_RATIO, PALM_RATIO, PALM_MAX_SPEED, FLOW_MAX_ERROR,
                      BLADE_LANDMARKS)

PALM_LANDMARKS = [0, 5, 9, 13, 17]     # wrist + knuckles: the steady part of the hand
LK_PARAMS = dict(winSize=(31, 31), maxLevel=3,
                 criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 10, 0.03))


class FingerTrail:
    """The trail of one fingertip."""

    def __init__(self):
        self.trail = deque(maxlen=12)
        self.reset()

    def reset(self):
        self.trail.clear()
        self.smooth_pos = None

    def update(self, raw, t):
        if self.smooth_pos is None:
            self.smooth_pos = raw.copy()
        else:
            self.smooth_pos = SMOOTHING * self.smooth_pos + (1 - SMOOTHING) * raw
        self.trail.append((float(self.smooth_pos[0]), float(self.smooth_pos[1]), t))

    def advance(self, disp, t, w, h):
        """The hand was lost: move the fingertip along with the hand."""
        if self.smooth_pos is None:
            return
        self.smooth_pos = np.clip(self.smooth_pos + disp, [0, 0], [w, h])
        self.trail.append((float(self.smooth_pos[0]), float(self.smooth_pos[1]), t))


class HandTrack:
    """One hand: its palm position, speed and the trails of its fingertips."""

    def __init__(self):
        self.fingers = {lm: FingerTrail() for lm in BLADE_LANDMARKS}
        self.reset()

    def reset(self):
        for finger in self.fingers.values():
            finger.reset()
        self.anchor = None                # palm centre
        self.vel = np.zeros(2)            # palm velocity in pixels / second
        self.last_time = 0.0
        self.last_seen = -10.0
        self.flow_pts = None              # palm points followed by optical flow

    def is_free(self, t):
        """True if this track is not following any hand right now."""
        return self.anchor is None or t - self.last_seen >= LOST_GRACE

    def update(self, pts, t):
        """The hand was detected."""
        palm = pts[PALM_LANDMARKS].mean(axis=0)
        if self.anchor is not None and 0 < t - self.last_time < 0.2:
            dt = max(t - self.last_time, 0.01)
            self.vel = 0.5 * self.vel + 0.5 * (palm - self.anchor) / dt
        else:
            self.vel = np.zeros(2)
        self.anchor = palm
        for lm, finger in self.fingers.items():
            finger.update(pts[lm], t)
        self.last_time = t
        self.last_seen = t
        self.flow_pts = pts[PALM_LANDMARKS].copy()

    def lost(self, t, w, h, flow):
        """The hand was NOT detected: keep following it."""
        gap = t - self.last_seen
        if gap >= LOST_GRACE:
            self.reset()                  # gone for good
            return
        if self.anchor is None:
            return
        dt = max(t - self.last_time, 0.01)

        disp = None
        if self.flow_pts is not None:     # 1) follow the real image motion
            disp = flow(self.flow_pts)
            if disp is None:
                self.flow_pts = None
        if disp is not None:
            self.vel = 0.5 * self.vel + 0.5 * disp / dt
        elif gap <= PREDICT_TIME and np.linalg.norm(self.vel) >= PREDICT_MIN_SPEED:
            disp = self.vel * dt          # 2) backup: keep going in the same direction
        else:
            return

        if self.flow_pts is not None:
            self.flow_pts = self.flow_pts + disp
        self.anchor = self.anchor + disp
        for finger in self.fingers.values():
            finger.advance(disp, t, w, h)
        self.last_time = t


class HandTracker:
    """Finds hands in a background thread, so the game never waits for the scan."""

    def __init__(self):
        self.hands = mp.solutions.hands.Hands(
            max_num_hands=MAX_HANDS,
            model_complexity=0,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self.tracks = [HandTrack() for _ in range(MAX_HANDS)]
        self.gestures = []                # "fist" / "palm" seen in the latest scan
        self.fps = 0.0                    # hand scans per second
        self._prev_gray = None
        self._gray = None

        self._cond = threading.Condition()
        self._lock = threading.Lock()
        self._pending = None              # newest frame waiting to be scanned
        self._result = None               # newest scan result waiting to be used
        self._running = True
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    # ---------- background thread ----------
    def submit(self, frame, stamp):
        """Gives the thread a new frame. Older frames not yet scanned are dropped."""
        with self._cond:
            self._pending = (frame, stamp)
            self._cond.notify()

    def _worker(self):
        last_done = None
        reported = False
        while True:
            with self._cond:
                while self._running and self._pending is None:
                    self._cond.wait(0.1)
                if not self._running:
                    return
                frame, stamp = self._pending
                self._pending = None
            try:
                h, w = frame.shape[:2]
                small = cv2.resize(frame, (DETECT_W, DETECT_H))
                gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
                rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                rgb.flags.writeable = False
                result = self.hands.process(rgb)

                detections = []                       # (21 landmarks in pixels, gesture)
                if result.multi_hand_landmarks:
                    for hand in result.multi_hand_landmarks:
                        pts = np.array([[lm.x * w, lm.y * h] for lm in hand.landmark])
                        detections.append((pts, self._gesture(pts)))

                done = time.time()
                if last_done is not None:
                    self.fps = 0.9 * self.fps + 0.1 / max(done - last_done, 1e-3)
                last_done = done
                with self._lock:
                    self._result = (stamp, detections, gray, w, h)
            except Exception as err:                  # keep scanning even after an odd frame
                if not reported:
                    print(f"Hand scan problem: {err}")
                    reported = True

    # ---------- main thread ----------
    @property
    def trails(self):
        """The trails of every fingertip of every hand (each one can slice)."""
        return [f.trail for t in self.tracks for f in t.fingers.values()]

    @staticmethod
    def _gesture(pts):
        """Recognises a fist or an open palm from the 21 hand landmarks."""
        wrist = pts[0]
        ratios = []
        for tip, knuckle in ((8, 5), (12, 9), (16, 13), (20, 17)):
            d_tip = np.linalg.norm(pts[tip] - wrist)
            d_knuckle = np.linalg.norm(pts[knuckle] - wrist) + 1e-6
            ratios.append(d_tip / d_knuckle)
        if all(r < FIST_RATIO for r in ratios):
            return "fist"
        if all(r > PALM_RATIO for r in ratios):
            return "palm"
        return None

    def _flow_disp(self, pts, w, h):
        """How far the hand moved since the previous scan, from optical flow. None if unsure."""
        if self._prev_gray is None or self._gray is None:
            return None
        scale = np.array([DETECT_W / w, DETECT_H / h], np.float32)
        p0 = (pts * scale).astype(np.float32).reshape(-1, 1, 2)
        p1, status, err = cv2.calcOpticalFlowPyrLK(self._prev_gray, self._gray,
                                                   p0, None, **LK_PARAMS)
        if p1 is None:
            return None
        good = (status.reshape(-1) == 1) & (err.reshape(-1) < FLOW_MAX_ERROR)
        if good.sum() < 2:
            return None
        move = (p1.reshape(-1, 2) - p0.reshape(-1, 2))[good]
        disp = np.median(move, axis=0) / scale
        if np.linalg.norm(disp) > 0.4 * w:            # unrealistic jump
            return None
        return disp

    def _assign(self, palms, t, w):
        """Matches detected hands to hand tracks. Returns {track index: detection index}."""
        max_dist = MATCH_DIST_FRACTION * w
        pairs = []
        for di, palm in enumerate(palms):
            for ti, tr in enumerate(self.tracks):
                if not tr.is_free(t):
                    pairs.append((float(np.linalg.norm(palm - tr.anchor)), di, ti))
        pairs.sort()

        track_to_det, used = {}, set()
        for dist, di, ti in pairs:                    # nearest pairs first
            if dist <= max_dist and ti not in track_to_det and di not in used:
                track_to_det[ti] = di
                used.add(di)

        for di in range(len(palms)):                  # new hands take a free track
            if di in used:
                continue
            for ti, tr in enumerate(self.tracks):
                if ti not in track_to_det and tr.is_free(t):
                    tr.reset()
                    track_to_det[ti] = di
                    used.add(di)
                    break
        return track_to_det

    def update(self):
        """Call every frame. Uses the newest scan result if there is one."""
        with self._lock:
            res, self._result = self._result, None
        if res is None:
            return
        stamp, detections, gray, w, h = res
        self._gray = gray

        palms = [pts[PALM_LANDMARKS].mean(axis=0) for pts, _ in detections]
        assigned = self._assign(palms, stamp, w)

        def flow(points):
            return self._flow_disp(points, w, h)

        self.gestures = []
        for ti, track in enumerate(self.tracks):
            if ti in assigned:
                pts, gesture = detections[assigned[ti]]
                track.update(pts, stamp)
                if gesture == "palm" and np.linalg.norm(track.vel) > PALM_MAX_SPEED:
                    gesture = None                    # a moving palm is just slicing
                if gesture:
                    self.gestures.append(gesture)
            else:
                track.lost(stamp, w, h, flow)

        self._prev_gray = gray

    def hand_count(self, now):
        return sum(1 for t in self.tracks if now - t.last_seen < 0.25)

    def clear_trail(self):
        for t in self.tracks:
            t.reset()

    def close(self):
        with self._cond:
            self._running = False
            self._cond.notify_all()
        self._thread.join(timeout=2.0)
        self.hands.close()