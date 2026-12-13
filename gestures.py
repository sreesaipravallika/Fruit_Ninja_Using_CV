import cv2

from settings import FIST_HOLD, PALM_HOLD
from utils import put_centered


class GestureControl:
    """Turns held hand gestures (fist / open palm) into game commands."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.fist_since = None
        self.palm_since = None
        self.fist_armed = True      # a gesture must be released before it can fire again
        self.palm_armed = True
        self.fist_progress = 0.0    # 0..1, used to draw the hold bar
        self.palm_progress = 0.0

    @staticmethod
    def _hold(active, since, armed, now, hold):
        if not active:
            return None, True, 0.0, False
        if since is None:
            since = now
        if not armed:
            return since, False, 0.0, False
        progress = min(1.0, (now - since) / hold)
        if progress >= 1.0:
            return since, False, 0.0, True
        return since, True, progress, False

    def update(self, gestures, now, fist_ok, palm_ok):
        """Returns (fist_done, palm_done): True on the frame a gesture was held long enough."""
        fist = fist_ok and "fist" in gestures
        palm = palm_ok and "palm" in gestures and "fist" not in gestures
        (self.fist_since, self.fist_armed,
         self.fist_progress, fist_done) = self._hold(
            fist, self.fist_since, self.fist_armed, now, FIST_HOLD)
        (self.palm_since, self.palm_armed,
         self.palm_progress, palm_done) = self._hold(
            palm, self.palm_since, self.palm_armed, now, PALM_HOLD)
        return fist_done, palm_done


def draw_hold_bar(frame, label, fraction):
    """A progress bar at the bottom of the screen while a gesture is being held."""
    h, w = frame.shape[:2]
    bar_w = 260
    x0, y0 = (w - bar_w) // 2, h - 60
    put_centered(frame, label, y0 - 12, 0.8)
    cv2.rectangle(frame, (x0, y0), (x0 + bar_w, y0 + 14), (90, 90, 90), -1)
    cv2.rectangle(frame, (x0, y0), (x0 + int(bar_w * fraction), y0 + 14), (0, 215, 255), -1)