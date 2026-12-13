import math
import time

import cv2

from settings import MIN_SLICE_SPEED, HIT_PADDING, TRAIL_LIFETIME


def _segment_distance(px, py, ax, ay, bx, by):
    """Shortest distance from point (px, py) to the line segment a-b."""
    abx, aby = bx - ax, by - ay
    denom = abx * abx + aby * aby
    if denom == 0:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * abx + (py - ay) * aby) / denom
    t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
    return math.hypot(px - (ax + t * abx), py - (ay + t * aby))


def is_sliced(trail, fx, fy, fr, now):
    """True if a fast swipe along this trail passes through the fruit."""
    limit = fr + HIT_PADDING
    prev = None
    for x, y, t in trail:
        if now - t >= 0.25:
            continue
        if prev is not None:
            dt = t - prev[2]
            if dt <= 0.2:
                speed = math.hypot(x - prev[0], y - prev[1]) / max(dt, 0.016)
                if speed > MIN_SLICE_SPEED and \
                        _segment_distance(fx, fy, prev[0], prev[1], x, y) <= limit:
                    return True
        prev = (x, y, t)
    return False


def draw_trail(frame, trail):
    now = time.time()
    pts = [(int(x), int(y), t) for x, y, t in trail if now - t < TRAIL_LIFETIME]
    for i in range(1, len(pts)):
        if pts[i][2] - pts[i - 1][2] > 0.2:
            continue
        age = now - pts[i][2]
        thickness = max(2, int(14 * (1 - age / TRAIL_LIFETIME)))
        cv2.line(frame, pts[i - 1][:2], pts[i][:2], (255, 255, 0), thickness)