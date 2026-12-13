import math
import random

import cv2
import numpy as np

from settings import POWERUP_CHANCE, FREEZE_DURATION, FREEZE_SLOWDOWN, DOUBLE_DURATION
from fruit_sprites import (BASE, SS, JUICE, _BASE_SPRITES,
                           _new, _circle, _ellipse, _line, _finish)
from utils import put_text

POWERUP_KINDS = ("freeze", "double")


# ---------------- power-up pictures (registered so they draw like fruits) ----------------
def _freeze_sprite():
    img = _new()
    _circle(img, (128, 128), 84, (255, 215, 150))
    _circle(img, (128, 128), 80, (230, 150, 60), 6)
    _ellipse(img, (92, 94), (12, 20), 35, (255, 245, 220))        # shine
    for k in range(6):                                             # snowflake
        a = math.radians(k * 60)
        ca, sa = math.cos(a), math.sin(a)
        _line(img, (128, 128), (128 + 62 * ca, 128 + 62 * sa), (255, 255, 255), 7)
        bx, by = 128 + 40 * ca, 128 + 40 * sa
        for s in (-1, 1):
            b = a + s * math.radians(45)
            _line(img, (bx, by), (bx + 18 * math.cos(b), by + 18 * math.sin(b)),
                  (255, 255, 255), 5)
    _circle(img, (128, 128), 8, (255, 255, 255))
    return _finish(img)


def _double_sprite():
    img = _new()
    _circle(img, (128, 128), 84, (0, 200, 255))
    _circle(img, (128, 128), 80, (0, 140, 210), 7)
    _circle(img, (128, 128), 64, (0, 170, 235), 3)
    font = cv2.FONT_HERSHEY_DUPLEX
    scale, thick = 10.0, 30
    (tw, th), _ = cv2.getTextSize("x2", font, scale, thick)
    org = (BASE * SS // 2 - tw // 2, BASE * SS // 2 + th // 2)
    cv2.putText(img, "x2", org, font, scale, (255, 255, 255, 255), thick + 24, cv2.LINE_AA)
    cv2.putText(img, "x2", org, font, scale, (0, 90, 170, 255), thick, cv2.LINE_AA)
    return _finish(img)


_BASE_SPRITES["freeze"] = _freeze_sprite()
_BASE_SPRITES["double"] = _double_sprite()
JUICE["freeze"] = (255, 210, 120)    # splash colours
JUICE["double"] = (0, 215, 255)


# ---------------- power-up logic ----------------
class PowerUps:
    def __init__(self):
        self.reset()

    def reset(self):
        self.freeze_until = 0.0
        self.double_until = 0.0
        self.banner = None            # (text, colour, start_time)

    def pick_kind(self):
        """Returns 'freeze', 'double' or None for a newly launched fruit."""
        if random.random() < POWERUP_CHANCE:
            return random.choice(POWERUP_KINDS)
        return None

    def activate(self, kind, now):
        if kind == "freeze":
            self.freeze_until = now + FREEZE_DURATION
            self.banner = ("FREEZE!", (255, 220, 140), now)
        elif kind == "double":
            self.double_until = now + DOUBLE_DURATION
            self.banner = ("DOUBLE POINTS!", (0, 215, 255), now)

    def time_scale(self, now):
        return FREEZE_SLOWDOWN if now < self.freeze_until else 1.0

    def score_multiplier(self, now):
        return 2 if now < self.double_until else 1

    def draw_background(self, frame, now):
        """Blue tint while frozen. Call before drawing fruits."""
        if now < self.freeze_until:
            tint = np.full_like(frame, (255, 170, 80))
            cv2.addWeighted(frame, 0.75, tint, 0.25, 0, dst=frame)

    def draw_hud(self, frame, now):
        h, w = frame.shape[:2]
        y = 140
        timers = ((self.freeze_until, FREEZE_DURATION, "FREEZE", (255, 220, 140)),
                  (self.double_until, DOUBLE_DURATION, "DOUBLE POINTS", (0, 215, 255)))
        for until, duration, label, col in timers:
            remaining = until - now
            if remaining > 0:
                put_text(frame, f"{label} {remaining:.1f}s", (20, y), 0.8, col, 2)
                cv2.rectangle(frame, (20, y + 10),
                              (20 + int(200 * remaining / duration), y + 20), col, -1)
                y += 55

        if self.banner:
            text, col, start = self.banner
            if now - start > 1.2:
                self.banner = None
            else:
                (tw, _), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 1.6, 4)
                put_text(frame, text, ((w - tw) // 2, 170), 1.6, col, 4)