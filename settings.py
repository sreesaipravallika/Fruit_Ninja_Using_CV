
# ---------------- Settings ----------------
CAM_W, CAM_H = 960, 540
GRAVITY = 1400.0          # pixels / second^2
MAX_LIVES = 3
TRAIL_LIFETIME = 0.25     # seconds a trail point stays visible
MIN_SLICE_SPEED = 350.0   # pixels / second needed to count as a slice
BOMB_CHANCE = 0.15
SMOOTHING = 0.3           # 0 = no smoothing (fastest), higher = smoother but laggier
LOST_GRACE = 0.2          # seconds to keep the trail alive if tracking drops briefly
HIT_PADDING = 12          # extra pixels around fruit to make slicing more forgiving
DETECT_W, DETECT_H = 640, 360   # smaller image used only for hand detection

FRUIT_COLORS = [
    (60, 60, 230),    # red (BGR)
    (40, 160, 255),   # orange
    (60, 220, 255),   # yellow
    (80, 200, 80),    # green
    (200, 80, 200),   # purple
]
COMBO_WINDOW = 0.4        # seconds between slices that still count as one combo
COMBO_MESSAGE_TIME = 1.0  # seconds the "COMBO" message stays on screen
POWERUP_CHANCE = 0.10     # chance that a launched fruit is a power-up
FREEZE_DURATION = 5.0     # seconds
FREEZE_SLOWDOWN = 0.35    # 1.0 = normal speed, lower = slower
DOUBLE_DURATION = 5.0     # seconds
# ---- levels / difficulty ----
POINTS_PER_LEVEL = 12         # score needed per level
SPAWN_INTERVAL_START = 0.04    # seconds between launches at level 1
SPAWN_INTERVAL_STEP = 0.07    # launches get this much faster each level
SPAWN_INTERVAL_MIN = 0.6     # never faster than this
BOMB_CHANCE_PER_LEVEL = 0.01  # extra bomb chance per level (starts from BOMB_CHANCE)
BOMB_CHANCE_MAX = 0.35        # bomb chance never goes above this
# ---- bomb screen effects ----
SHAKE_TIME = 0.6       # seconds the screen shakes
SHAKE_STRENGTH = 28    # maximum shake in pixels
FLASH_TIME = 0.5       # seconds the white flash fades out
# ---- hands, motion prediction, gestures ----
MAX_HANDS = 2               # 1 = one hand only, 2 = slice with either hand
PREDICT_TIME = 0.15         # seconds a lost hand keeps moving in the trail
PREDICT_MIN_SPEED = 400.0   # only predict if the hand was moving this fast (pixels/s)
MATCH_DIST_FRACTION = 0.3   # a hand that jumps farther than this fraction of the screen width is a different hand
FIST_RATIO = 1.2            # fingertip distance / knuckle distance (from wrist): below this = curled
PALM_RATIO = 1.5            # above this = straight
PALM_MAX_SPEED = 300.0      # an open palm only counts when the hand is fairly still (pixels/s)
FIST_HOLD = 0.7             # seconds to hold a fist to pause or resume
PALM_HOLD = 1.2             # seconds to hold an open palm to restart
# ---- fast-swipe tracking ----
CAM_FPS = 60              # requested camera speed (the camera uses the fastest it supports)
CAM_EXPOSURE = None       # None = automatic. For less motion blur in a bright room try -6 (or -7)
FLOW_MAX_ERROR = 40.0     # optical-flow tracking quality limit (lower = stricter)
# ---- juice splash ----
STAIN_TIME = 3.5          # seconds a juice stain stays on the screen
STAIN_ALPHA = 0.75        # stain strength (0 to 1)
MAX_STAINS = 14           # stains on screen at once
DROPLETS_PER_SLICE = 16   # juice drops and pulp bits per slice

# ---- blades: which fingertips can slice ----
# 4 = thumb, 8 = index, 12 = middle, 16 = ring, 20 = pinky
BLADE_LANDMARKS = (4, 8, 12, 16, 20)   # use (8,) for the index finger only
