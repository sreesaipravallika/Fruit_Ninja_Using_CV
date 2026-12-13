import math
import random

import cv2
import numpy as np

from settings import GRAVITY, STAIN_TIME, STAIN_ALPHA, MAX_STAINS, DROPLETS_PER_SLICE
from slice_effect import FLESH, DEFAULT_FLESH

FADE_TIME = 1.0        # a stain fades out during its last second


def _direction(trail, now):
    """Unit vector of the swipe that cut the fruit."""
    pts = [p for p in trail if now - p[2] < 0.15]
    if len(pts) >= 2:
        dx, dy = pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]
        length = math.hypot(dx, dy)
        if length > 5:
            return dx / length, dy / length
    a = random.uniform(0, math.pi)
    return math.cos(a), math.sin(a)


def _make_stain(color, ux, uy):
    """Draws a juice splat: a blob, flying dots along the swipe, streaks and drips."""
    size = 240
    c = size // 2
    mask = np.zeros((size, size), np.uint8)
    shine = np.zeros((size, size), np.uint8)

    for _ in range(6):                                    # central blob
        ox, oy = random.uniform(-14, 14), random.uniform(-14, 14)
        cv2.circle(mask, (int(c + ox), int(c + oy)), random.randint(16, 30),
                   255, -1, cv2.LINE_AA)

    base = math.atan2(uy, ux)
    for _ in range(22):                                   # splatter dots
        ang = base + (math.pi if random.random() < 0.5 else 0) + random.gauss(0, 0.55)
        if random.random() < 0.25:
            ang = random.uniform(0, 2 * math.pi)
        dist = random.uniform(35, 105)
        r = max(2, int(random.uniform(3, 11) * (1.15 - dist / 120)))
        x, y = c + math.cos(ang) * dist, c + math.sin(ang) * dist
        cv2.circle(mask, (int(x), int(y)), r, 255, -1, cv2.LINE_AA)
        if random.random() < 0.35:                        # streak back toward the centre
            sx, sy = c + math.cos(ang) * dist * 0.45, c + math.sin(ang) * dist * 0.45
            cv2.line(mask, (int(sx), int(sy)), (int(x), int(y)), 255,
                     max(1, r // 2), cv2.LINE_AA)

    for _ in range(random.randint(1, 3)):                 # drips running down
        x = c + random.randint(-18, 18)
        length = random.randint(25, 70)
        cv2.line(mask, (x, c + 10), (x, c + 10 + length), 255,
                 random.randint(3, 6), cv2.LINE_AA)
        cv2.circle(mask, (x, c + 10 + length), random.randint(4, 7), 255, -1, cv2.LINE_AA)

    cv2.circle(shine, (c - 8, c - 8), 9, 255, -1)         # wet shine
    cv2.circle(shine, (c + 10, c - 4), 5, 255, -1)

    mask = cv2.GaussianBlur(mask, (5, 5), 0)
    shine = cv2.bitwise_and(cv2.GaussianBlur(shine, (9, 9), 0), mask)

    alpha = mask.astype(np.float32) / 255.0 * STAIN_ALPHA
    gloss = shine.astype(np.float32) / 255.0 * 0.6
    base_col = np.array(color, np.float32)
    light = base_col * 0.5 + 127.0
    col = base_col[None, None, :] * (1 - gloss[..., None]) + light[None, None, :] * gloss[..., None]
    return np.dstack([col * alpha[..., None], alpha * 255.0]).astype(np.uint8)


def _blit_fade(frame, sprite, x0, y0, fade):
    """Blends a premultiplied BGRA sprite onto the frame, scaled by `fade` (0 to 1)."""
    sh, sw = sprite.shape[:2]
    fx0, fy0 = max(x0, 0), max(y0, 0)
    fx1, fy1 = min(x0 + sw, frame.shape[1]), min(y0 + sh, frame.shape[0])
    if fx0 >= fx1 or fy0 >= fy1:
        return
    sub = sprite[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0].astype(np.float32) * fade
    roi = frame[fy0:fy1, fx0:fx1]
    out = sub[..., :3] + roi.astype(np.float32) * (1.0 - sub[..., 3:4] / 255.0)
    roi[:] = np.clip(out, 0, 255).astype(np.uint8)


class Stain:
    def __init__(self, sprite, x, y):
        self.sprite = sprite
        self.x, self.y = x, y
        self.age = 0.0


class Droplet:
    """A flying drop of juice or a bit of pulp."""

    def __init__(self, x, y, vx, vy, color, flesh, pulp, r):
        self.x, self.y = x, y
        self.px, self.py = x, y
        self.vx, self.vy = vx, vy
        self.color, self.flesh = color, flesh
        self.pulp = pulp
        self.r = r
        self.life = random.uniform(0.45, 0.9)
        self.angle = random.uniform(0, 180)

    def update(self, dt):
        self.px, self.py = self.x, self.y
        self.vy += GRAVITY * 0.7 * dt
        self.vx *= max(0.0, 1 - 1.2 * dt)                 # a little air drag
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        self.angle += 300 * dt

    def draw(self, frame):
        r = max(1, int(self.r * min(1.0, self.life / 0.25)))   # shrinks at the end
        c = (int(self.x), int(self.y))
        if self.pulp:
            cv2.ellipse(frame, c, (r + 2, r), int(self.angle), 0, 360,
                        self.flesh, -1, cv2.LINE_AA)
        else:
            cv2.line(frame, (int(self.px), int(self.py)), c, self.color,
                     max(1, int(r * 1.3)), cv2.LINE_AA)
            cv2.circle(frame, c, r, self.color, -1, cv2.LINE_AA)
            if r >= 4:
                cv2.circle(frame, (c[0] - r // 3, c[1] - r // 3), max(1, r // 3),
                           (255, 255, 255), -1, cv2.LINE_AA)


class SplashEffects:
    """Juice stains that stay on the screen, plus flying droplets and pulp."""

    def __init__(self):
        self.stains = []
        self.droplets = []

    def clear(self):
        self.stains.clear()
        self.droplets.clear()

    def add(self, fruit, trail, now):
        ux, uy = _direction(trail, now)
        color = tuple(int(v) for v in fruit.color)
        flesh = FLESH.get(fruit.kind, DEFAULT_FLESH)

        self.stains.append(Stain(_make_stain(color, ux, uy), fruit.x, fruit.y))
        if len(self.stains) > MAX_STAINS:
            self.stains.pop(0)

        base = math.atan2(uy, ux)
        for i in range(DROPLETS_PER_SLICE):
            pulp = (i % 4 == 0)
            ang = base + (math.pi if random.random() < 0.5 else 0) + random.gauss(0, 0.7)
            if random.random() < 0.3:
                ang = random.uniform(0, 2 * math.pi)
            speed = random.uniform(250, 750)
            r = random.randint(3, 5) if pulp else random.randint(3, 8)
            self.droplets.append(Droplet(
                fruit.x, fruit.y,
                math.cos(ang) * speed + fruit.vx * 0.3,
                math.sin(ang) * speed + fruit.vy * 0.3,
                color, flesh, pulp, r))

    def update(self, dt):
        for s in self.stains:
            s.age += dt
        self.stains = [s for s in self.stains if s.age < STAIN_TIME]
        for d in self.droplets:
            d.update(dt)
        self.droplets = [d for d in self.droplets if d.life > 0]

    def draw_stains(self, frame):
        """Draw before the fruits, so the fruits appear on top of the stains."""
        for s in self.stains:
            fade = min(1.0, (STAIN_TIME - s.age) / FADE_TIME)
            if fade <= 0:
                continue
            sh, sw = s.sprite.shape[:2]
            _blit_fade(frame, s.sprite, int(s.x - sw / 2), int(s.y - sh / 2), fade)

    def draw_droplets(self, frame):
        for d in self.droplets:
            d.draw(frame)