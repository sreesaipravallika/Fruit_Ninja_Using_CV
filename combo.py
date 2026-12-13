from settings import COMBO_WINDOW, COMBO_MESSAGE_TIME
from utils import put_text


class ComboTracker:
    def __init__(self):
        self.reset()

    def reset(self):
        self.count = 0
        self.last_slice = 0.0
        self.message = None   # (text, x, y, start_time)

    def register_slice(self, now, x, y):
        """Call once per sliced fruit. Returns the bonus points to add."""
        if self.count > 0 and now - self.last_slice <= COMBO_WINDOW:
            self.count += 1
        else:
            self.count = 1
        self.last_slice = now

        bonus = 0
        if self.count >= 2:
            bonus = self.count - 1
            self.message = (f"COMBO x{self.count}  +{bonus}", x, y, now)
        return bonus

    def draw(self, frame, now):
        if self.message is None:
            return
        text, x, y, start = self.message
        age = now - start
        if age > COMBO_MESSAGE_TIME:
            self.message = None
            return
        h, w = frame.shape[:2]
        rise = int(40 * age / COMBO_MESSAGE_TIME)      # text floats upward
        tx = int(min(max(x - 120, 10), w - 330))       # keep it on screen
        ty = int(max(y - rise, 40))
        put_text(frame, text, (tx, ty), 1.1, (0, 255, 255), 3)