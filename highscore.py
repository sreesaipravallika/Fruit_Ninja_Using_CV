import json
from pathlib import Path

from utils import put_text, put_centered

# saved next to this file, e.g. Compute_Vision_Game/highscore.json
SAVE_FILE = Path(__file__).with_name("highscore.json")


class HighScore:
    def __init__(self):
        self.best = self._load()

    def _load(self):
        try:
            with open(SAVE_FILE, "r") as f:
                return max(0, int(json.load(f).get("best", 0)))
        except (OSError, ValueError, TypeError, AttributeError):
            return 0     # no file yet, or the file is damaged

    def _save(self):
        try:
            with open(SAVE_FILE, "w") as f:
                json.dump({"best": self.best}, f)
        except OSError:
            print("Could not save the high score.")

    def submit(self, score):
        """Saves the score if it beats the best. Returns True for a new record."""
        if score > self.best:
            self.best = score
            self._save()
            return True
        return False

    def draw_best(self, frame, score):
        w = frame.shape[1]
        put_text(frame, f"BEST: {max(self.best, score)}", (w - 200, 180),
                 0.8, (0, 215, 255), 2)

    def draw_game_over(self, frame, new_record, y):
        if new_record:
            put_centered(frame, "NEW HIGH SCORE!", y, 1.2, (0, 215, 255), 3)
        else:
            put_centered(frame, f"Best: {self.best}", y, 1.0)