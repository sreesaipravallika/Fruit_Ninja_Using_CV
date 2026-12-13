import random

import cv2

from settings import (POINTS_PER_LEVEL, SPAWN_INTERVAL_START, SPAWN_INTERVAL_STEP,
                      SPAWN_INTERVAL_MIN, BOMB_CHANCE, BOMB_CHANCE_PER_LEVEL,
                      BOMB_CHANCE_MAX)
from utils import put_text

BANNER_TIME = 1.3   # seconds the "LEVEL N" banner stays on screen


class LevelManager:
    def __init__(self):
        self.reset()

    def reset(self):
        self.level = 1
        self.banner_start = None

    def update(self, score, now):
        """Call every frame. Raises the level when the score is high enough."""
        new_level = 1 + score // POINTS_PER_LEVEL
        if new_level > self.level:
            self.level = new_level
            self.banner_start = now

    @property
    def spawn_interval(self):
        """Seconds between launches (shorter at higher levels)."""
        return max(SPAWN_INTERVAL_MIN,
                   SPAWN_INTERVAL_START - SPAWN_INTERVAL_STEP * (self.level - 1))

    @property
    def bomb_chance(self):
        return min(BOMB_CHANCE_MAX,
                   BOMB_CHANCE + BOMB_CHANCE_PER_LEVEL * (self.level - 1))

    def group_size(self):
        """How many fruits are launched together."""
        lvl = self.level
        if lvl == 1:
            return 1
        if lvl == 2:
            return random.choice([1, 1, 2])
        if lvl <= 4:
            return random.choice([1, 2, 2])
        if lvl <= 7:
            return random.choice([2, 2, 3])
        return random.choice([2, 3, 3, 4])

    def draw(self, frame, now, score):
        h, w = frame.shape[:2]

        # level number and progress bar toward the next level (top right)
        x = w - 200
        put_text(frame, f"LEVEL {self.level}", (x, 125), 0.8, (255, 200, 0), 2)
        progress = (score % POINTS_PER_LEVEL) / POINTS_PER_LEVEL
        cv2.rectangle(frame, (x, 135), (x + 160, 143), (90, 90, 90), -1)
        cv2.rectangle(frame, (x, 135), (x + int(160 * progress), 143), (255, 200, 0), -1)

        # "LEVEL N" banner when you level up
        if self.banner_start is not None:
            if now - self.banner_start > BANNER_TIME:
                self.banner_start = None
            else:
                text = f"LEVEL {self.level}!"
                (tw, _), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 1.6, 4)
                put_text(frame, text, ((w - tw) // 2, 240), 1.6, (255, 200, 0), 4)