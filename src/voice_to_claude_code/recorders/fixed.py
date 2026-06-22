"""Fixed-duration recorder — captures exactly N seconds then returns."""

from __future__ import annotations

import numpy as np

from ..audio import DEFAULT_SAMPLE_RATE, record_blocking
from .base import Recorder


class FixedDurationRecorder(Recorder):
    """``python -m voice_to_claude_code --duration 5``-style one-shot."""

    def __init__(self, seconds: float, *,
                 sample_rate: int = DEFAULT_SAMPLE_RATE,
                 device: int | None = None):
        if seconds <= 0:
            raise ValueError("--duration must be > 0")
        self._seconds = seconds
        self._sr = sample_rate
        self._device = device

    def record_one(self) -> np.ndarray:
        return record_blocking(
            self._seconds, sample_rate=self._sr, device=self._device)


__all__ = ["FixedDurationRecorder"]
