# Hand-Tracking Fruit Ninja

A real-time computer vision game. A webcam watches you, MediaPipe finds your hands, and you slice flying fruit by swiping your fingertips through the air. No controller or keyboard is needed to play.

## Features

- Slice fruit with any fingertip of either hand
- Seven fruits plus bombs, all drawn by code (no image files needed)
- Combos, sliced fruit that splits in two, and juice and pulp splashes with fading stains
- Power-ups: freeze (slows everything) and double points
- Levels: faster launches, more fruits at once and more bombs as your score grows
- Saved high score
- Slice-to-start menu with 1 player and 2 player (split screen) modes
- Gesture controls: fist to pause, open palm to restart
- Sound effects made by code, screen shake and flash on a bomb hit

## Requirements

- Windows 10 or 11 with a webcam (developed and tested on Windows)
- Python 3.12 (3.9 to 3.12 should work; **Python 3.13 or newer will not install MediaPipe**)

## Installation

Open a terminal in the project folder, then:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks the activate script, run this first (it only lasts for that window):

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Run

```powershell
python fruit_ninja.py
```

Or double-click `run_game.bat`.

## How to play

| Action | How |
|---|---|
| Slice | Swipe any fingertip quickly through a fruit |
| Choose a mode | Slice the watermelon (1 player) or the apple (2 players), or press 1 or 2 |
| Pause or resume | Hold a fist for about 0.7 seconds (or press P) |
| Restart | Hold an open palm still for about 1.2 seconds when paused or on the game-over screen (or press R) |
| Fullscreen | Press F |
| Quit | Press Q |

Avoid the bombs. Missing 3 fruits ends the game.

**Two players:** stand side by side in front of the camera. The left half of the screen is Player 1 and the right half is Player 2. Each player uses one hand in their own half. The game ends when both players are out, and the higher score wins.

## Tips for good tracking

- Light your hands from the front. Dim light causes motion blur.
- Keep your hand 40 to 80 cm from the camera.
- Watch the numbers at the top right: `TRACK` is hand scans per second (aim for 20 or more), and `HANDS` is how many hands are seen.

## Project structure

```
Compute_Vision_Game/
├── fruit_ninja.py     main game loop (run this file)
├── settings.py        every tunable number
├── camera.py          threaded webcam reader
├── hand_tracker.py    MediaPipe thread, smoothing, optical flow, prediction
├── gestures.py        fist and open palm detection
├── objects.py         fruits and particles
├── fruit_sprites.py   fruit images drawn by code
├── slicing.py         slice detection and blade trail
├── slice_effect.py    sliced fruit halves
├── splash.py          juice and pulp splash
├── combo.py           combo bonus and message
├── powerups.py        freeze and double points
├── levels.py          levels and difficulty
├── highscore.py       saved best score (highscore.json)
├── two_player.py      split-screen two-player mode
├── menu.py            slice-to-start fruit
├── screen_fx.py       screen shake and flash
├── sounds.py          sound effects
├── utils.py           text drawing helpers
├── requirements.txt   packages to install
└── run_game.bat       double-click launcher
```

## Settings you may want to change (`settings.py`)

| Setting | What it does |
|---|---|
| `POINTS_PER_LEVEL` | Score needed per level |
| `BOMB_CHANCE`, `BOMB_CHANCE_MAX` | How many bombs appear |
| `BLADE_LANDMARKS` | Which fingertips slice. `(8,)` means index finger only |
| `MAX_HANDS` | 1 for one hand (faster), 2 for two hands |
| `SMOOTHING` | Higher is smoother but laggier. Lower is faster but jumpier |
| `MIN_SLICE_SPEED` | Lower it if slices do not register |
| `CAM_EXPOSURE` | Try -6 to reduce motion blur in a bright room |
| `DETECT_W`, `DETECT_H` | Smaller (for example 480 and 270) gives faster hand scanning |
| `FIST_HOLD`, `PALM_HOLD` | How long a gesture must be held |

## Your own sounds (optional)

Create a folder named `sounds` next to `fruit_ninja.py` and add `.wav` or `.ogg` files named `slice1.wav`, `bomb.wav`, `miss.wav` and `powerup.wav`. Any sound you leave out uses the built-in one.

## Troubleshooting

| Problem | Fix |
|---|---|
| `No module named 'cv2'` | Activate the `.venv` and run `pip install -r requirements.txt` |
| pip fails while building numpy | You are on a Python that is too new. Use Python 3.12 |
| `module 'mediapipe' has no attribute 'solutions'` | MediaPipe is too new. Run `pip install -r requirements.txt` again |
| Hand not detected | Add front light, step back a little, show an open hand |
| No sound | Run `pip install pygame`. The terminal prints "Sound is off" if it is missing |
| Wrong camera | In `camera.py`, change `cv2.VideoCapture(0, ...)` to `1` |
| Warnings about `inference_feedback_manager` or `landmark_projection_calculator` | Harmless, ignore them |

## Built with

Python, OpenCV, MediaPipe Hands, NumPy and pygame.mixer.

## Roadmap

One Euro and Kalman filters, game modes and difficulty levels, versus attacks in two-player mode, whole-body slicing with MediaPipe Pose, PNG fruit art, a leaderboard and a Windows `.exe`.

## Author

[Sree Sai Pravallika]