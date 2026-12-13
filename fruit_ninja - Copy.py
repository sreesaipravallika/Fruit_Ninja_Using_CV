import time

import cv2

from settings import MAX_LIVES
from camera import ThreadedCamera
from hand_tracker import HandTracker
from objects import Fruit, Particle
from slicing import is_sliced, draw_trail
from combo import ComboTracker
from slice_effect import SliceEffects
from splash import SplashEffects
from powerups import PowerUps
from levels import LevelManager
from highscore import HighScore
from sounds import Sounds
from screen_fx import ScreenFX
from menu import SliceButton
from gestures import GestureControl, draw_hold_bar
from two_player import TwoPlayer
from utils import put_text, put_centered


def find_slicer(trails, x, y, r, now):
    """Returns the trail (fingertip) that is slicing this spot, or None."""
    for trail in trails:
        if is_sliced(trail, x, y, r, now):
            return trail
    return None


def main():
    camera = ThreadedCamera()
    tracker = HandTracker()
    combo = ComboTracker()
    effects = SliceEffects()
    splash = SplashEffects()
    powerups = PowerUps()
    level = LevelManager()
    highscore = HighScore()
    sounds = Sounds()
    fx = ScreenFX()
    button1 = SliceButton("watermelon", 55)    # slice it for 1 player
    button2 = SliceButton("apple", 55)         # slice it for 2 players
    gestures = GestureControl()

    fruits, particles = [], []
    score, lives = 0, MAX_LIVES
    mode = "one"              # "one" or "two" (split screen)
    two = None                # the split-screen game, only in two-player mode
    state = "menu"            # "menu", "playing", "paused" or "game_over"
    pause_start = 0.0         # when the current pause began
    paused_total = 0.0        # total time spent paused (game timers skip it)
    result_saved = False      # makes sure the score is saved only once per game
    new_record = False
    last_spawn = time.time()  # measured in game time (real time minus paused time)
    last_frame = time.time()
    fps = 0.0
    base_frame = None         # newest camera picture (mirrored)
    last_count = -1

    def new_game(new_mode=None):
        nonlocal score, lives, state, result_saved, new_record, last_spawn, mode, two
        if new_mode is not None:
            mode = new_mode
        fruits.clear()
        particles.clear()
        effects.clear()
        splash.clear()
        combo.reset()
        powerups.reset()
        level.reset()
        score, lives = 0, MAX_LIVES
        result_saved = False
        new_record = False
        last_spawn = time.time() - paused_total
        two = TwoPlayer() if mode == "two" else None
        state = "playing"

    window = "Fruit Ninja - Hand Edition"
    cv2.namedWindow(window, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
    fullscreen = False

    while True:
        if camera.failed:
            print("Could not read from webcam.")
            break
        cam_frame, stamp, count = camera.read()
        if cam_frame is None:                 # camera is still starting up
            cv2.waitKey(10)
            continue
        if count != last_count:               # a new camera picture arrived
            last_count = count
            base_frame = cv2.flip(cam_frame, 1)
            tracker.submit(base_frame, stamp)  # the hand scan runs in its own thread
        frame = base_frame
        h, w = frame.shape[:2]

        now = time.time()
        raw_dt = max(now - last_frame, 1e-3)
        dt = min(raw_dt, 0.05)
        last_frame = now
        fps = 0.9 * fps + 0.1 * (1.0 / raw_dt)

        tracker.update()
        trails = tracker.trails

        # ---------------- gestures: fist = pause / resume, open palm = restart ----------------
        fist_ok = state in ("playing", "paused")
        palm_ok = state == "paused" or (state == "game_over" and button1.is_ready(now))
        fist_done, palm_done = gestures.update(tracker.gestures, now, fist_ok, palm_ok)

        if state == "playing" and fist_done:
            state = "paused"
            pause_start = now
        elif state == "paused" and fist_done:
            paused_total += now - pause_start
            state = "playing"
        elif state == "paused" and palm_done:
            paused_total += now - pause_start
            new_game()                       # restarts in the same mode
        elif state == "game_over" and palm_done:
            new_game()

        # game time stands still while paused
        gnow = (pause_start if state == "paused" else now) - paused_total
        time_scale = powerups.time_scale(gnow)
        game_dt = 0.0 if state == "paused" else dt * time_scale

        frame = cv2.convertScaleAbs(frame, alpha=0.7, beta=0)
        powerups.draw_background(frame, gnow)

        # ---------------- one player: playing ----------------
        if state == "playing" and mode == "one":
            level.update(score, gnow)
            if gnow - last_spawn > level.spawn_interval / time_scale:
                for _ in range(level.group_size()):
                    fruits.append(Fruit(w, h, powerups.pick_kind(), level.bomb_chance))
                last_spawn = gnow

            for f in fruits:
                f.update(game_dt)
                slicer = None if f.sliced else find_slicer(trails, f.x, f.y, f.r, now)
                if slicer is not None:
                    f.sliced = True
                    if f.is_bomb:
                        state = "game_over"
                        sounds.play_bomb()
                        fx.trigger_bomb(now)
                        for _ in range(40):
                            particles.append(Particle(f.x, f.y, (0, 0, 255)))
                    else:
                        if f.is_powerup:
                            powerups.activate(f.kind, gnow)
                            sounds.play_powerup()
                        else:
                            gain = 1 + combo.register_slice(gnow, f.x, f.y)
                            score += gain * powerups.score_multiplier(gnow)
                            sounds.play_slice()
                        effects.add(f, slicer, now)
                        splash.add(f, slicer, now)

            remaining = []
            for f in fruits:
                if f.sliced:
                    continue
                if f.y - f.r > h and f.vy > 0:
                    if not f.is_bomb and not f.is_powerup:
                        sounds.play_miss()
                        lives -= 1
                        if lives <= 0:
                            state = "game_over"
                    continue
                remaining.append(f)
            fruits[:] = remaining

        # ---------------- two players: split screen ----------------
        if mode == "two" and two is not None:
            two.update(w, h, trails, 0.0 if state == "paused" else dt, now, gnow,
                       sounds, state == "playing")
            if state == "playing" and two.finished:
                state = "game_over"

        # ---- Save the score once when the game ends ----
        if state == "game_over" and not result_saved:
            if mode == "one":
                new_record = highscore.submit(score)
            result_saved = True
            button1.show(now, delay=1.2)     # the two start fruits appear after a short pause
            button2.show(now, delay=1.2)

        # ---------------- menu / game over: slice a fruit to (re)start ----------------
        cy = int(h * (0.55 if state == "menu" else 0.62))
        if state in ("menu", "game_over"):
            for btn, bx, new_mode in ((button1, w // 4, "one"), (button2, 3 * w // 4, "two")):
                hit, hit_trail = None, None
                for trail in trails:
                    hit = btn.check(trail, now, bx, cy)
                    if hit is not None:
                        hit_trail = trail
                        break
                if hit is not None:
                    new_game(new_mode)
                    sounds.play_slice()
                    effects.add(hit, hit_trail, now)
                    splash.add(hit, hit_trail, now)
                    break

        # ---- Halves, juice + particles (frozen while paused) ----
        effects.update(game_dt, h)
        splash.update(game_dt)
        for p in particles:
            p.update(game_dt)
        particles[:] = [p for p in particles if p.life > 0]

        # ---------------- drawing ----------------
        splash.draw_stains(frame)
        if mode == "two" and two is not None:
            two.draw(frame, now, gnow)
        if state in ("menu", "game_over"):
            button1.draw(frame, now, w // 4, cy)
            button2.draw(frame, now, 3 * w // 4, cy)
        for f in fruits:
            f.draw(frame)
        effects.draw(frame)
        splash.draw_droplets(frame)
        for p in particles:
            p.draw(frame)
        for trail in trails:
            draw_trail(frame, trail)
        combo.draw(frame, gnow)

        if state != "menu" and mode == "one":
            put_text(frame, f"Score: {score}", (20, 50), 1.2)
            put_text(frame, "Lives: " + "O " * lives + "x " * (MAX_LIVES - lives),
                     (20, 95), 1.0, (80, 80, 255))
            level.draw(frame, gnow, score)
            powerups.draw_hud(frame, gnow)
        put_text(frame, f"FPS {fps:.0f} | TRACK {tracker.fps:.0f}", (w - 330, 40),
                 0.7, (0, 255, 0), 2)
        hands_found = tracker.hand_count(now)
        put_text(frame, f"HANDS: {hands_found}" if hands_found else "HAND: LOST",
                 (w - 200, 80), 0.8,
                 (0, 255, 0) if hands_found else (0, 0, 255), 2)
        if mode == "one":
            highscore.draw_best(frame, score)

        if state in ("menu", "game_over"):
            left, right = frame[:, :w // 2], frame[:, w // 2:]
            if button1.is_ready(now):
                put_centered(left, "1 PLAYER", cy + 110, 1.1)
                put_centered(right, "2 PLAYERS", cy + 110, 1.1)
                put_centered(right, "split screen", cy + 140, 0.6, (200, 200, 200), 1)

        if state == "menu":
            put_centered(frame, "FRUIT NINJA", int(h * 0.2), 2.4, (0, 200, 255), 5)
            put_centered(frame, "HAND EDITION", int(h * 0.2) + 50, 0.9)
            if button1.is_ready(now):
                put_centered(frame, "Slice a fruit to choose. Swipe any finger fast through it.",
                             cy + 175, 0.65, (200, 200, 200), 1)
                put_centered(frame, "Fist = pause    Open palm = restart (when paused or game over)",
                             cy + 205, 0.6, (200, 200, 200), 1)
        elif state == "game_over":
            top = int(h * 0.2)
            put_centered(frame, "GAME OVER", top, 2.0, (0, 0, 255), 4)
            if mode == "two" and two is not None:
                put_centered(frame, two.winner_text(), top + 55, 1.3, (0, 215, 255), 3)
                put_centered(frame, f"P1: {two.sides[0].score}     P2: {two.sides[1].score}",
                             top + 100, 1.0)
            else:
                put_centered(frame, f"Final score: {score}", top + 55, 1.1)
                highscore.draw_game_over(frame, new_record, top + 105)
            if button1.is_ready(now):
                put_centered(frame, "Slice a fruit to play again, or hold an OPEN PALM still to restart",
                             cy + 175, 0.6, (200, 200, 200), 1)
        elif state == "paused":
            frame = cv2.convertScaleAbs(frame, alpha=0.45, beta=0)   # dim the screen
            put_centered(frame, "PAUSED", int(h * 0.3), 2.2, (0, 215, 255), 5)
            put_centered(frame, "Make a FIST to resume", int(h * 0.3) + 60, 1.0)
            put_centered(frame, "Hold an OPEN PALM to restart", int(h * 0.3) + 105, 1.0)

        # progress bar while a gesture is being held
        if gestures.fist_progress > 0:
            label = "PAUSING..." if state == "playing" else "RESUMING..."
            draw_hold_bar(frame, label, gestures.fist_progress)
        elif gestures.palm_progress > 0:
            draw_hold_bar(frame, "RESTARTING...", gestures.palm_progress)

        frame = fx.apply(frame, now)          # screen shake + flash on bomb hit

        cv2.imshow(window, frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == ord("f"):                   # toggle fullscreen
            fullscreen = not fullscreen
            cv2.setWindowProperty(window, cv2.WND_PROP_FULLSCREEN,
                                  cv2.WINDOW_FULLSCREEN if fullscreen else cv2.WINDOW_NORMAL)
        if key == ord("p"):                   # keyboard backup for pause
            if state == "playing":
                state = "paused"
                pause_start = now
            elif state == "paused":
                paused_total += now - pause_start
                state = "playing"
        if key == ord("r") and state != "playing":
            if state == "paused":
                paused_total += now - pause_start
            new_game()                        # restart in the same mode
        if key in (ord("1"), ord("2")) and state != "playing":
            if state == "paused":
                paused_total += now - pause_start
            new_game("one" if key == ord("1") else "two")

    # quitting mid-game still saves a new best (one-player only)
    if not result_saved and mode == "one":
        highscore.submit(score)

    tracker.close()
    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()