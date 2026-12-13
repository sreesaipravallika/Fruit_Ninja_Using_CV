import math
import random

import cv2

from settings import GRAVITY, BOMB_CHANCE
from fruit_sprites import FRUIT_KINDS, JUICE, draw_sprite


class Fruit:
    def __init__(self, w, h, kind=None, bomb_chance=BOMB_CHANCE):
        if kind is None:
            self.is_bomb = random.random() < bomb_chance
            self.kind = "bomb" if self.is_bomb else random.choice(FRUIT_KINDS)
        else:                                    # power-up fruit ("freeze" or "double")
            self.is_bomb = False
            self.kind = kind
        self.is_powerup = kind is not None

        self.r = random.randint(35, 55)          # hit-box radius
        self.size = int(self.r * 3)              # sprite size in pixels
        self.angle = 0.0 if self.is_bomb else random.uniform(0, 360)
        self.spin = random.uniform(-60, 60) if self.is_bomb else random.uniform(-240, 240)
        self.x = random.uniform(0.15 * w, 0.85 * w)
        self.y = h + self.r
        rise = random.uniform(0.55, 0.85) * h
        self.vy = -math.sqrt(2 * GRAVITY * rise)
        toward_center = (w / 2 - self.x) / (w / 2)
        self.vx = toward_center * random.uniform(50, 200) + random.uniform(-80, 80)
        self.color = JUICE[self.kind]            # splash colour when sliced
        self.sliced = False

    def update(self, dt):
        self.vy += GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.spin * dt

    def draw(self, frame):
        draw_sprite(frame, self.kind, self.size, self.x, self.y, self.angle)


class Particle:
    def __init__(self, x, y, color):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(150, 500)
        self.x, self.y = x, y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.color = color
        self.life = random.uniform(0.3, 0.7)

    def update(self, dt):
        self.vy += GRAVITY * 0.5 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt

    def draw(self, frame):
        cv2.circle(frame, (int(self.x), int(self.y)), 5, self.color, -1)