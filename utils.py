import cv2
import numpy as np


def put_text(frame, text, pos, scale=1.0, color=(255, 255, 255), thick=2):
    cv2.putText(frame, text, pos, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thick + 3)
    cv2.putText(frame, text, pos, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thick)


def point_to_segment_distance(p, a, b):
    """Shortest distance from point p to the line segment a-b."""
    p, a, b = np.array(p, float), np.array(a, float), np.array(b, float)
    ab = b - a
    denom = float(np.dot(ab, ab))
    if denom == 0:
        return float(np.linalg.norm(p - a))
    t = np.clip(np.dot(p - a, ab) / denom, 0, 1)
    return float(np.linalg.norm(p - (a + t * ab)))
def put_centered(frame, text, y, scale=1.0, color=(255, 255, 255), thick=2):
    (tw, _), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, thick)
    put_text(frame, text, ((frame.shape[1] - tw) // 2, y), scale, color, thick)