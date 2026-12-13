import math
import random

import cv2
import numpy as np

from settings import GRAVITY
from fruit_sprites import get_sprite

# colour of the fruit's inside (BGR), shown along the cut edge
FLESH = {
    "apple": (200, 235, 245),
    "orange": (60, 170, 255),
    "watermelon": (90, 90, 235),
    "banana": (190, 235, 245),
    "strawberry": (110, 110, 240),
    "lemon": (150, 245, 255),
    "grapes": (180, 120, 170),
    "freeze": (255, 240, 200),
    "double": (120, 230, 255),
}
DEFAULT_FLESH = (230, 230, 230)


def _blit(frame, sprite, x0, y0):
    """Alpha-blend a premultiplied BGRA sprite with its top-left corner at (x0, y0)."""
    h, w = sprite.shape[:2]
    fx0, fy0 = max(x0, 0), max(y0, 0)
    fx1, fy1 = min(x0 + w, frame.shape[1]), min(y0 + h, frame.shape[0])
    if fx0 >= fx1 or fy0 >= fy1:
        return
    sub = sprite[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0]
    roi = frame[fy0:fy1, fx0:fx1]
    alpha = sub[..., 3:4].astype(np.uint16)
    out = sub[..., :3].astype(np.uint16) + roi.astype(np.uint16) * (255 - alpha) // 255
    roi[:] = np.minimum(out, 255).astype(np.uint8)


class Piece:
    """One half of a sliced fruit."""

    def __init__(self, half, fx, fy, size, vx, vy, spin):
        pad = size // 2   # extra room so rotation never clips the piece
        self.canvas = cv2.copyMakeBorder(half, pad, pad, pad, pad,
                                         cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
        ys, xs = np.nonzero(self.canvas[..., 3] > 10)
        if len(xs):
            self.cx, self.cy = float(xs.mean()), float(ys.mean())   # centre of the piece
        else:
            self.cx = self.cy = self.canvas.shape[0] / 2
        centre = self.canvas.shape[0] / 2
        self.x = fx + (self.cx - centre)
        self.y = fy + (self.cy - centre)
        self.vx, self.vy = vx, vy
        self.spin = spin
        self.angle = 0.0

    def update(self, dt):
        self.vy += GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.spin * dt

    def is_dead(self, frame_h):
        return self.y - self.cy > frame_h

    def draw(self, frame):
        h, w = self.canvas.shape[:2]
        m = cv2.getRotationMatrix2D((self.cx, self.cy), self.angle, 1.0)
        rot = cv2.warpAffine(self.canvas, m, (w, h), flags=cv2.INTER_LINEAR,
                             borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        _blit(frame, rot, int(round(self.x - self.cx)), int(round(self.y - self.cy)))


class SliceEffects:
    def __init__(self):
        self.pieces = []

    def clear(self):
        self.pieces.clear()

    def add(self, fruit, trail, now):
        """Split a fruit into two halves along the direction of the swipe."""
        # swipe direction from the most recent trail points
        pts = [p for p in trail if now - p[2] < 0.15]
        if len(pts) >= 2:
            dx, dy = pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]
        else:
            dx = dy = 0.0
        length = math.hypot(dx, dy)
        if length < 5:
            a = random.uniform(0, math.pi)
            dx, dy, length = math.cos(a), math.sin(a), 1.0
        ux, uy = dx / length, dy / length
        nx, ny = -uy, ux                     # perpendicular to the cut

        # the fruit's sprite, rotated the way it currently looks on screen
        size = fruit.size
        sprite = get_sprite(fruit.kind, size)
        m = cv2.getRotationMatrix2D((size / 2, size / 2), fruit.angle, 1.0)
        sprite = cv2.warpAffine(sprite, m, (size, size), flags=cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))

        yy, xx = np.mgrid[0:size, 0:size]
        side = (xx - size / 2) * nx + (yy - size / 2) * ny   # which side of the cut
        flesh = np.array(FLESH.get(fruit.kind, DEFAULT_FLESH), np.float32)

        for sign in (1, -1):
            half = sprite.copy()
            keep = (side * sign) >= 0
            half[~keep] = 0
            edge = keep & (np.abs(side) <= 3.0)               # thin strip along the cut
            alpha = half[..., 3].astype(np.float32) / 255.0
            flesh_px = flesh[None, None, :] * alpha[..., None]
            half[..., :3][edge] = np.clip(flesh_px[edge], 0, 255).astype(np.uint8)

            speed = random.uniform(120, 220)
            vx = fruit.vx + sign * nx * speed
            vy = fruit.vy * 0.4 + sign * ny * speed
            spin = sign * random.uniform(120, 360)
            self.pieces.append(Piece(half, fruit.x, fruit.y, size, vx, vy, spin))

    def update(self, dt, frame_h):
        for p in self.pieces:
            p.update(dt)
        self.pieces = [p for p in self.pieces if not p.is_dead(frame_h)]

    def draw(self, frame):
        for p in self.pieces:
            p.draw(frame)