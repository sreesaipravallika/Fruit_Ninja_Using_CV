import math
import random

import cv2
import numpy as np

BASE = 256   # size of each base sprite
SS = 4       # supersampling factor, makes edges smooth

FRUIT_KINDS = ["apple", "orange", "watermelon", "banana",
               "strawberry", "lemon", "grapes"]

# splash colour when a fruit is sliced (BGR)
JUICE = {
    "apple": (60, 60, 230),
    "orange": (30, 150, 255),
    "watermelon": (90, 90, 240),
    "banana": (120, 230, 255),
    "strawberry": (60, 60, 235),
    "lemon": (80, 235, 255),
    "grapes": (170, 70, 140),
    "bomb": (0, 0, 255),
}

# soft light from the top-left, gives every sprite a 3D look
_yy, _xx = np.mgrid[0:BASE, 0:BASE].astype(np.float32)
_d = np.hypot(_xx - 0.35 * BASE, _yy - 0.30 * BASE) / BASE
_GRADIENT = np.clip(1.2 - 0.75 * _d, 0.7, 1.2).astype(np.float32)


# ---------------- drawing helpers (coordinates are in 256x256 space) ----------------
def _new():
    return np.zeros((BASE * SS, BASE * SS, 4), np.uint8)


def _p(x, y):
    return (int(round(x * SS)), int(round(y * SS)))


def _circle(img, c, r, col, thick=-1):
    t = -1 if thick < 0 else max(1, int(thick * SS))
    cv2.circle(img, _p(*c), int(r * SS), col + (255,), t, cv2.LINE_AA)


def _ellipse(img, c, axes, angle, col):
    cv2.ellipse(img, _p(*c), (int(axes[0] * SS), int(axes[1] * SS)),
                angle, 0, 360, col + (255,), -1, cv2.LINE_AA)


def _poly(img, pts, col):
    arr = np.array([_p(x, y) for x, y in pts], np.int32)
    cv2.fillPoly(img, [arr], col + (255,), cv2.LINE_AA)


def _polyline(img, pts, col, thick):
    arr = np.array([_p(x, y) for x, y in pts], np.int32)
    cv2.polylines(img, [arr], False, col + (255,), max(1, int(thick * SS)), cv2.LINE_AA)


def _line(img, a, b, col, thick):
    cv2.line(img, _p(*a), _p(*b), col + (255,), max(1, int(thick * SS)), cv2.LINE_AA)


def _finish(img):
    """Shrink to final size with correct alpha, add shading."""
    f = img.astype(np.float32)
    f[..., :3] *= f[..., 3:4] / 255.0                 # premultiply alpha
    small = cv2.resize(f, (BASE, BASE), interpolation=cv2.INTER_AREA)
    small[..., :3] *= _GRADIENT[..., None]
    small[..., :3] = np.minimum(small[..., :3], small[..., 3:4])
    return np.clip(np.rint(small), 0, 255).astype(np.uint8)


# ---------------- the fruits ----------------
def _apple():
    img = _new()
    red = (45, 45, 215)
    _circle(img, (104, 146), 66, red)
    _circle(img, (152, 146), 66, red)
    _circle(img, (128, 160), 68, red)
    _ellipse(img, (128, 88), (15, 8), 0, (30, 30, 150))          # top dip
    _line(img, (128, 90), (137, 46), (30, 70, 110), 9)            # stem
    _ellipse(img, (162, 54), (26, 11), -25, (60, 175, 70))        # leaf
    _ellipse(img, (92, 122), (13, 24), 30, (150, 150, 255))       # shine
    return _finish(img)


def _orange():
    img = _new()
    _circle(img, (128, 130), 84, (20, 140, 245))
    rng = random.Random(7)
    for _ in range(70):                                            # peel texture
        a = rng.uniform(0, 2 * math.pi)
        r = 74 * math.sqrt(rng.random())
        _circle(img, (128 + r * math.cos(a), 130 + r * math.sin(a)), 2, (10, 110, 215))
    _circle(img, (128, 52), 9, (40, 110, 60))
    _ellipse(img, (152, 48), (22, 9), -20, (60, 170, 60))
    _ellipse(img, (96, 100), (12, 20), 35, (130, 200, 255))
    return _finish(img)


def _watermelon():
    img = _new()
    _circle(img, (128, 130), 86, (70, 170, 60))
    stripes = img.copy()
    for k in range(-5, 6):
        xb = 128 + k * 22
        pts = [(xb + 16 * math.sin(y / 22.0 + k * 0.7), y) for y in range(30, 232, 6)]
        _polyline(stripes, pts, (30, 105, 30), 9)
    mask = img[..., 3] == 255
    img[mask] = stripes[mask]                                      # stripes stay inside
    _line(img, (128, 48), (128, 28), (40, 90, 70), 8)
    _ellipse(img, (96, 100), (12, 22), 35, (150, 215, 140))
    return _finish(img)


def _banana():
    img = _new()
    n = 48
    center = [(36 + 184 * (i / n), 80 + 100 * (1 - (2 * (i / n) - 1) ** 2))
              for i in range(n + 1)]
    edge_a, edge_b = [], []
    for i, (x, y) in enumerate(center):
        t = i / n
        a, b = center[max(i - 1, 0)], center[min(i + 1, n)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        length = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / length, tx / length
        half = (4 + 38 * math.sin(math.pi * t) ** 0.7) / 2
        edge_a.append((x + nx * half, y + ny * half))
        edge_b.append((x - nx * half, y - ny * half))
    _poly(img, edge_a + edge_b[::-1], (45, 215, 250))
    _polyline(img, edge_a, (25, 150, 205), 4)                      # darker underside
    _circle(img, center[0], 10, (40, 70, 100))                     # stem end
    _circle(img, center[-1], 6, (35, 60, 90))                      # tip
    return _finish(img)


def _strawberry():
    img = _new()
    red = (45, 45, 215)
    _circle(img, (128, 112), 72, red)
    _poly(img, [(62, 128), (194, 128), (128, 210)], red)
    _circle(img, (128, 204), 14, red)
    mask = (img[..., 3] == 255).astype(np.uint8)
    inner = cv2.erode(mask, np.ones((14 * SS, 14 * SS), np.uint8))
    for row, gy in enumerate(range(95, 215, 22)):                  # seeds
        for gx in range(66, 196, 26):
            x = gx + (13 if row % 2 else 0)
            if inner[int(gy * SS), int(x * SS)]:
                _ellipse(img, (x, gy), (3.5, 5.5), 0, (110, 220, 240))
    for phi in (-25, 25, 155, 205, 90):                            # leaves
        c = (128 + 24 * math.cos(math.radians(phi)), 72 + 14 * math.sin(math.radians(phi)))
        _ellipse(img, c, (30, 10), phi, (60, 170, 60))
    _line(img, (128, 66), (128, 40), (50, 120, 50), 7)
    _ellipse(img, (92, 112), (10, 18), 30, (140, 140, 255))
    return _finish(img)


def _lemon():
    img = _new()
    yellow = (50, 225, 245)
    ang = -25
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    _ellipse(img, (128, 128), (84, 62), ang, yellow)
    for s in (-1, 1):                                              # pointed ends
        _circle(img, (128 + s * 86 * ca, 128 + s * 86 * sa), 13, yellow)
    _ellipse(img, (104, 108), (18, 9), ang, (170, 245, 255))
    return _finish(img)


def _grapes():
    img = _new()
    pts = [(70, 75), (110, 75), (150, 75), (190, 75),
           (90, 112), (130, 112), (170, 112),
           (110, 149), (150, 149), (130, 186)]
    _line(img, (130, 55), (134, 28), (40, 80, 110), 8)             # stem
    _ellipse(img, (156, 40), (24, 10), -20, (60, 170, 60))         # leaf
    for (x, y) in pts:
        _circle(img, (x, y), 26, (140, 45, 110))
        _circle(img, (x, y), 26, (100, 25, 75), 3)
        _circle(img, (x - 8, y - 8), 6, (210, 150, 190))
    return _finish(img)


def _bomb():
    img = _new()
    _circle(img, (128, 142), 80, (40, 40, 40))
    _circle(img, (128, 142), 73, (50, 50, 235), 5)                 # red warning ring
    _poly(img, [(102, 62), (154, 62), (148, 82), (108, 82)], (110, 110, 110))   # cap
    _polyline(img, [(128, 62), (138, 46), (154, 42), (166, 32)], (60, 100, 150), 6)  # fuse
    for k in range(8):                                             # spark
        a = math.radians(k * 45)
        _line(img, (170, 30), (170 + 14 * math.cos(a), 30 + 14 * math.sin(a)), (0, 230, 255), 3)
    _circle(img, (170, 30), 6, (255, 255, 255))
    _ellipse(img, (96, 116), (14, 26), 35, (150, 150, 150))        # shine
    return _finish(img)


_BUILDERS = {
    "apple": _apple, "orange": _orange, "watermelon": _watermelon,
    "banana": _banana, "strawberry": _strawberry, "lemon": _lemon,
    "grapes": _grapes, "bomb": _bomb,
}
_BASE_SPRITES = {name: build() for name, build in _BUILDERS.items()}
_size_cache = {}


# ---------------- drawing on the game frame ----------------
def get_sprite(kind, size):
    key = (kind, size)
    if key not in _size_cache:
        _size_cache[key] = cv2.resize(_BASE_SPRITES[kind], (size, size),
                                      interpolation=cv2.INTER_AREA)
    return _size_cache[key]


def draw_sprite(frame, kind, size, cx, cy, angle):
    sprite = get_sprite(kind, size)
    if angle:
        m = cv2.getRotationMatrix2D((size / 2, size / 2), angle, 1.0)
        sprite = cv2.warpAffine(sprite, m, (size, size), flags=cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))

    x0, y0 = int(cx - size / 2), int(cy - size / 2)
    fx0, fy0 = max(x0, 0), max(y0, 0)
    fx1, fy1 = min(x0 + size, frame.shape[1]), min(y0 + size, frame.shape[0])
    if fx0 >= fx1 or fy0 >= fy1:
        return                                                     # fully off screen

    sub = sprite[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0]
    roi = frame[fy0:fy1, fx0:fx1]
    alpha = sub[..., 3:4].astype(np.uint16)
    out = sub[..., :3].astype(np.uint16) + roi.astype(np.uint16) * (255 - alpha) // 255
    roi[:] = np.minimum(out, 255).astype(np.uint8)