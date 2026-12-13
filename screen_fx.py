import random

import cv2
import numpy as np

from settings import SHAKE_TIME, SHAKE_STRENGTH, FLASH_TIME


class ScreenFX:
    """Screen shake and white flash when a bomb is hit."""

    def __init__(self):
        self.start = -1e9

    def trigger_bomb(self, now):
        self.start = now

    def apply(self, frame, now):
        """Call on the finished frame, right before showing it."""
        age = now - self.start
        if age < 0 or age > max(SHAKE_TIME, FLASH_TIME):
            return frame
        h, w = frame.shape[:2]

        if age < SHAKE_TIME:
            mag = SHAKE_STRENGTH * (1 - age / SHAKE_TIME)     # shake fades out
            dx = int(random.uniform(-mag, mag))
            dy = int(random.uniform(-mag, mag))
            m = np.float32([[1, 0, dx], [0, 1, dy]])
            frame = cv2.warpAffine(frame, m, (w, h), borderMode=cv2.BORDER_REPLICATE)

        if age < FLASH_TIME:
            a = 0.85 * (1 - age / FLASH_TIME) ** 2            # flash fades out
            white = np.full_like(frame, 255)
            frame = cv2.addWeighted(frame, 1 - a, white, a, 0)

        return frame