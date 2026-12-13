import os
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import random
from pathlib import Path

import numpy as np

try:
    import pygame
    HAVE_PYGAME = True
except ImportError:
    HAVE_PYGAME = False

# optional: put your own recordings here (slice1.wav, bomb.wav, miss.wav, powerup.wav ...)
SOUND_DIR = Path(__file__).with_name("sounds")


class Sounds:
    def __init__(self):
        self.enabled = False
        if not HAVE_PYGAME:
            print("Sound is off. To turn it on run: pip install pygame")
            return
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        except pygame.error as err:
            print(f"Sound is off: {err}")
            return

        pygame.mixer.set_num_channels(16)          # lets many slices overlap
        self.sr, _, self.channels = pygame.mixer.get_init()
        self.rng = np.random.default_rng()

        # your own recordings are used if present, otherwise the built-in sounds
        self._slices = self._load("slice") or [self._make_slice(p) for p in (0.9, 1.0, 1.15, 1.3)]
        self._bombs = self._load("bomb") or [self._make_bomb()]
        self._misses = self._load("miss") or [self._make_miss()]
        self._powerups = self._load("powerup") or [self._make_powerup()]
        self.enabled = True

    # ---------- helpers ----------
    def _load(self, prefix):
        """Loads sounds/<prefix>*.wav or .ogg if the folder exists."""
        found = []
        if SOUND_DIR.is_dir():
            for f in sorted(SOUND_DIR.iterdir()):
                if f.stem.lower().startswith(prefix) and f.suffix.lower() in (".wav", ".ogg"):
                    try:
                        snd = pygame.mixer.Sound(str(f))
                        snd.set_volume(0.8)
                        found.append(snd)
                    except pygame.error as err:
                        print(f"Could not load {f.name}: {err}")
        return found

    def _t(self, duration):
        n = int(self.sr * duration)
        return n, np.arange(n) / self.sr

    @staticmethod
    def _norm(x):
        return x / (np.max(np.abs(x)) + 1e-9)

    def _bandpass(self, x, freqs, q):
        """Resonant band-pass filter whose centre frequency can change over time."""
        fc = (2 * np.sin(np.pi * np.minimum(freqs, self.sr / 7) / self.sr)).tolist()
        xs = x.tolist()
        inv_q = 1.0 / q
        out = [0.0] * len(xs)
        low = band = 0.0
        for i, v in enumerate(xs):
            low += fc[i] * band
            high = v - low - band * inv_q
            band += fc[i] * high
            out[i] = band
        return np.array(out)

    def _to_sound(self, sig, volume):
        sig = sig / (np.max(np.abs(sig)) + 1e-9) * volume
        fade = max(1, int(0.004 * self.sr))          # tiny fades remove clicks
        sig[:fade] *= np.linspace(0, 1, fade)
        sig[-fade:] *= np.linspace(1, 0, fade)
        data = (sig * 32767).astype(np.int16)
        if self.channels > 1:
            data = np.ascontiguousarray(np.column_stack([data] * self.channels))
        return pygame.sndarray.make_sound(data)

    # ---------- the sounds ----------
    def _make_slice(self, pitch):
        """Fruit slice: airy swish + wet squelch + blade impact."""
        n, t = self._t(0.35)
        rng = self.rng

        # 1) swish: fast airy sweep
        swish_env = np.exp(-((t - 0.035) / 0.03) ** 2)
        swish = self._norm(self._bandpass(
            rng.standard_normal(n), np.linspace(2500, 6000, n) * pitch, 1.3)) * swish_env

        # 2) wet squelch: resonant noise sweeping downward with a bubbly texture
        t0 = 0.03
        fade_in = np.clip((t - t0) / 0.01, 0, 1)
        squelch_env = fade_in * np.exp(-np.maximum(t - t0, 0) * 13)
        tex = np.convolve(rng.standard_normal(n), np.ones(220) / 220, mode="same")
        tex = 0.35 + 0.65 * np.abs(tex) / (np.max(np.abs(tex)) + 1e-9)
        squelch = self._norm(self._bandpass(
            rng.standard_normal(n), np.linspace(1500, 380, n) * pitch, 5.0)) * squelch_env * tex

        # 3) impact: very short click plus a low thump
        click = self._norm(rng.standard_normal(n) * np.exp(-t * 450))
        thump = np.sin(2 * np.pi * np.cumsum(150 * np.exp(-t * 25) + 55) / self.sr) * np.exp(-t * 40)

        sig = 0.45 * swish + 1.0 * squelch + 0.35 * click + 0.5 * thump
        return self._to_sound(sig, 0.75)

    def _make_bomb(self):
        n, t = self._t(1.1)
        low = np.convolve(self.rng.standard_normal(n), np.ones(48) / 48, mode="same")
        low /= np.max(np.abs(low))
        crackle = self.rng.standard_normal(n) * np.exp(-t * 25)
        freq = 110 * np.exp(-t * 4) + 35
        thump = np.sin(2 * np.pi * np.cumsum(freq) / self.sr) * np.exp(-t * 4)
        sig = 0.9 * low * np.exp(-t * 4.5) + 0.35 * crackle + 0.9 * thump
        return self._to_sound(sig, 0.9)

    def _make_miss(self):
        n, t = self._t(0.4)
        phase = 2 * np.pi * np.cumsum(np.linspace(420, 150, n)) / self.sr
        sig = (np.sin(phase) + 0.3 * np.sin(2 * phase)) * np.exp(-t * 5)
        return self._to_sound(sig, 0.5)

    def _make_powerup(self):
        parts = []
        for freq, dur in ((660, 0.07), (880, 0.07), (1320, 0.28)):
            n, t = self._t(dur)
            parts.append(np.sin(2 * np.pi * freq * t) * np.exp(-t * 12))
        return self._to_sound(np.concatenate(parts), 0.5)

    # ---------- play ----------
    def play_slice(self):
        if self.enabled:
            random.choice(self._slices).play()

    def play_bomb(self):
        if self.enabled:
            random.choice(self._bombs).play()

    def play_miss(self):
        if self.enabled:
            random.choice(self._misses).play()

    def play_powerup(self):
        if self.enabled:
            random.choice(self._powerups).play()