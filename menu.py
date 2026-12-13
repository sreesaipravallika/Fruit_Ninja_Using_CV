import math
from types import SimpleNamespace

from fruit_sprites import JUICE, draw_sprite
from slicing import is_sliced


class SliceButton:
    """A big fruit you slice to start or restart the game."""

    def __init__(self, kind="watermelon", radius=60):
        self.kind = kind
        self.r = radius
        self.size = int(radius * 3)
        self.active_from = 0.0

    def show(self, now, delay=0.0):
        """Makes the button appear after `delay` seconds."""
        self.active_from = now + delay

    def is_ready(self, now):
        return now >= self.active_from

    def _bob(self, now):
        return 8 * math.sin(now * 2.5)          # gentle floating

    def _angle(self, now):
        return (now * 40) % 360                 # slow spin

    def check(self, trail, now, cx, cy):
        """Returns a fruit-like object if the player sliced it, otherwise None."""
        if not self.is_ready(now):
            return None
        y = cy + self._bob(now)
        if is_sliced(trail, cx, y, self.r, now):
            return SimpleNamespace(kind=self.kind, size=self.size,
                                   angle=self._angle(now), x=cx, y=y,
                                   vx=0.0, vy=-150.0, color=JUICE[self.kind])
        return None

    def draw(self, frame, now, cx, cy):
        if self.is_ready(now):
            draw_sprite(frame, self.kind, self.size, cx, cy + self._bob(now),
                        self._angle(now))