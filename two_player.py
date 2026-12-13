import cv2
import numpy as np

from settings import MAX_LIVES
from objects import Fruit, Particle
from slicing import is_sliced
from slice_effect import SliceEffects
from splash import SplashEffects
from combo import ComboTracker
from powerups import PowerUps
from levels import LevelManager
from utils import put_text, put_centered


class PlayerSide:
    """One player's half of the screen: their own fruits, score, lives and power-ups.
    Everything here uses coordinates local to that half."""

    def __init__(self, name):
        self.name = name
        self.reset()

    def reset(self):
        self.fruits, self.particles = [], []
        self.effects = SliceEffects()
        self.splash = SplashEffects()
        self.combo = ComboTracker()
        self.powerups = PowerUps()
        self.level = LevelManager()
        self.score = 0
        self.lives = MAX_LIVES
        self.out = False
        self.last_spawn = None

    def update(self, x0, x1, h, trails, dt, now, gnow, sounds, playing):
        width = x1 - x0
        scale = self.powerups.time_scale(gnow)
        gdt = dt * scale

        if playing and not self.out:
            # ---- level + spawning ----
            self.level.update(self.score, gnow)
            if self.last_spawn is None:
                self.last_spawn = gnow
            if gnow - self.last_spawn > self.level.spawn_interval / scale:
                for _ in range(self.level.group_size()):
                    self.fruits.append(Fruit(width, h, self.powerups.pick_kind(),
                                             self.level.bomb_chance))
                self.last_spawn = gnow

            # this player's fingertips, shifted into the coordinates of their half
            local = [[(x - x0, y, t) for (x, y, t) in tr] for tr in trails]

            # ---- move fruits + slice detection ----
            for f in self.fruits:
                f.update(gdt)
                if f.x - f.r < 0:                      # bounce off the screen edge / divider
                    f.x, f.vx = f.r, abs(f.vx)
                elif f.x + f.r > width:
                    f.x, f.vx = width - f.r, -abs(f.vx)
                if f.sliced:
                    continue
                slicer = next((tr for tr in local
                               if is_sliced(tr, f.x, f.y, f.r, now)), None)
                if slicer is None:
                    continue
                f.sliced = True
                if f.is_bomb:
                    self.out = True
                    sounds.play_bomb()
                    for _ in range(40):
                        self.particles.append(Particle(f.x, f.y, (0, 0, 255)))
                else:
                    if f.is_powerup:
                        self.powerups.activate(f.kind, gnow)
                        sounds.play_powerup()
                    else:
                        gain = 1 + self.combo.register_slice(gnow, f.x, f.y)
                        self.score += gain * self.powerups.score_multiplier(gnow)
                        sounds.play_slice()
                    self.effects.add(f, slicer, now)
                    self.splash.add(f, slicer, now)

            # ---- missed fruits ----
            remaining = []
            for f in self.fruits:
                if f.sliced:
                    continue
                if f.y - f.r > h and f.vy > 0:
                    if not f.is_bomb and not f.is_powerup:
                        sounds.play_miss()
                        self.lives -= 1
                        if self.lives <= 0:
                            self.out = True
                    continue
                remaining.append(f)
            self.fruits[:] = remaining

        if self.out:
            self.fruits.clear()

        self.effects.update(gdt, h)
        self.splash.update(gdt)
        for p in self.particles:
            p.update(gdt)
        self.particles[:] = [p for p in self.particles if p.life > 0]

    def draw(self, view, now, gnow, active):
        """active = False once the whole game is over: the scoreboard is hidden
        so it can't overlap the GAME OVER text in the middle."""
        h, w = view.shape[:2]
        if self.powerups.time_scale(gnow) < 1.0:       # blue tint while frozen
            tint = np.full_like(view, (255, 170, 80))
            view[:] = cv2.addWeighted(view, 0.75, tint, 0.25, 0)

        self.splash.draw_stains(view)
        for f in self.fruits:
            f.draw(view)
        self.effects.draw(view)
        self.splash.draw_droplets(view)
        for p in self.particles:
            p.draw(view)

        if not active:
            return

        self.combo.draw(view, gnow)
        put_text(view, f"{self.name}: {self.score}", (20, 50), 1.1)
        put_text(view, "Lives: " + "O " * self.lives + "x " * (MAX_LIVES - self.lives),
                 (20, 95), 0.9, (80, 80, 255))
        self.level.draw(view, gnow, self.score)
        self.powerups.draw_hud(view, gnow)

        if self.out:
            view[:] = cv2.convertScaleAbs(view, alpha=0.5)
            put_centered(view, "OUT!", h // 2, 1.8, (0, 0, 255), 4)


class TwoPlayer:
    """Split-screen game: left half = player 1, right half = player 2."""

    def __init__(self):
        self.sides = [PlayerSide("P1"), PlayerSide("P2")]

    @property
    def finished(self):
        return all(s.out for s in self.sides)

    @staticmethod
    def _bounds(w):
        mid = w // 2
        return [(0, mid), (mid, w)]

    def update(self, w, h, trails, dt, now, gnow, sounds, playing):
        for side, (x0, x1) in zip(self.sides, self._bounds(w)):
            # a fingertip belongs to the player whose half it is in
            mine = [tr for tr in trails if tr and x0 <= tr[-1][0] < x1]
            side.update(x0, x1, h, mine, dt, now, gnow, sounds, playing)

    def draw(self, frame, now, gnow):
        h, w = frame.shape[:2]
        for side, (x0, x1) in zip(self.sides, self._bounds(w)):
            side.draw(frame[:, x0:x1], now, gnow, not self.finished)
        cv2.line(frame, (w // 2, 0), (w // 2, h), (255, 255, 255), 2)

    def winner_text(self):
        a, b = self.sides[0].score, self.sides[1].score
        if a > b:
            return "PLAYER 1 WINS!"
        if b > a:
            return "PLAYER 2 WINS!"
        return "IT'S A DRAW!"