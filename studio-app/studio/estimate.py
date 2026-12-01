"""Duration estimates, generation-time estimates and the progress model.

Facts used:
- MEASURED_SPEED: wall-clock time / audio length for VoxCPM2 on the user's Colab T4 with a cloned voice,
  torch.compile off, measured 2026-11-27 on ~16 s clips (2 runs, median). Not a guarantee for other clips.
- The model's own progress bar counts up to an upper bound (max_len) and stops early, so it cannot be shown as a
  percentage. Progress here = iterations so far / expected iterations (learned from earlier paragraphs), and falls
  back to elapsed / expected time until the first paragraph has taught us the iteration rate.
"""
from dataclasses import dataclass, field

MEASURED_SPEED = [(4, 1.19), (6, 1.44), (10, 1.95), (16, 2.66), (30, 4.32)]
DEFAULT_CPS = 13.6          # spoken chars per audio second with prompt-continuation, 380-char chunks (13.0-14.4 over 11 chunks, L4, 2026-11-29); recalibrates per voice
ITERS_PER_AUDIO_S = 6.25    # measured on the real model: 64 iterations for 10.24 s, and 6.25 again over 3 paragraphs


def gen_speed(steps, table=MEASURED_SPEED):
    """Seconds of generation per second of audio at `steps` quality steps (piecewise-linear over measured points)."""
    if steps <= table[0][0]:
        (x0, y0), (x1, y1) = table[0], table[1]
    elif steps >= table[-1][0]:
        (x0, y0), (x1, y1) = table[-2], table[-1]
    else:
        for k in range(1, len(table)):
            if steps <= table[k][0]:
                (x0, y0), (x1, y1) = table[k - 1], table[k]
                break
    return y0 + (y1 - y0) * (steps - x0) / (x1 - x0)


@dataclass
class Calibration:
    """Per-voice numbers learned from finished paragraphs (exponential moving average)."""
    cps: float | None = None            # spoken characters per second of audio
    iters_per_s: float | None = None    # model iterations per second of audio
    runs: int = 0
    alpha: float = 0.5
    speed_factor: float | None = None   # this GPU's speed relative to the T4 table (1.0 = same as measured)

    def _ema(self, old, new):
        return new if old is None else old + self.alpha * (new - old)

    def update(self, chars, audio_s, iters=None, wall_s=None, steps=None):
        if audio_s <= 0 or chars <= 0:
            return
        self.cps = self._ema(self.cps, chars / audio_s)
        if iters:
            self.iters_per_s = self._ema(self.iters_per_s, iters / audio_s)
        if wall_s and steps and audio_s >= 0.5 and wall_s >= 0.01:      # ignore degenerate timings
            self.speed_factor = self._ema(self.speed_factor, (wall_s / audio_s) / gen_speed(steps))
        self.runs += 1

    def to_dict(self):
        return {"cps": self.cps, "iters_per_s": self.iters_per_s, "runs": self.runs, "speed_factor": self.speed_factor}

    @classmethod
    def from_dict(cls, d):
        return cls(d.get("cps"), d.get("iters_per_s"), d.get("runs", 0), speed_factor=d.get("speed_factor"))


def estimate_audio_seconds(chars, calib=None, pauses=0.0):
    cps = (calib.cps if calib and calib.cps else DEFAULT_CPS)
    return chars / cps + pauses


def estimate_generation_seconds(audio_s, steps, calib=None):
    factor = calib.speed_factor if calib and calib.speed_factor else 1.0
    return audio_s * gen_speed(steps) * factor


@dataclass
class ProgressModel:
    """Fraction complete for ONE generation call. Never decreases; never reaches 1.0 before the call returns.
    The model does a fixed number of iterations per second of audio (ITERS_PER_AUDIO_S), so progress = iterations /
    (expected audio seconds x that rate). The only guess is the expected audio length, which calibration tightens."""
    expected_audio_s: float
    steps: int
    calib: Calibration | None = None
    cap: float = 0.99
    _best: float = 0.0
    _base_iters: int = 0
    _last_iters: int = 0
    attempts: int = 1

    def fraction(self, elapsed_s, iters):
        if iters < self._last_iters:                  # the model restarted (bad-take retry): keep what we had
            self._base_iters += self._last_iters
            self.attempts += 1
        self._last_iters = iters
        total_iters = self._base_iters + iters
        rate = (self.calib.iters_per_s if self.calib and self.calib.iters_per_s else ITERS_PER_AUDIO_S)
        if iters > 0:
            frac = total_iters / max(1.0, self.expected_audio_s * rate)
        else:                                          # before the first iteration the model is still warming up
            frac = min(0.05, elapsed_s / max(0.001, estimate_generation_seconds(self.expected_audio_s, self.steps, self.calib)))
        frac = min(self.cap, max(0.0, frac))
        self._best = max(self._best, frac)
        return self._best
