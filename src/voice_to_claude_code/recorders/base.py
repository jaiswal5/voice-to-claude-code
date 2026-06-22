"""Abstract recorder interface.

A recorder is anything that, on demand, captures one mono float32
audio buffer and returns it. The four shipped recorder flavors are:

* :class:`FixedDurationRecorder` — N seconds, fixed
* :class:`EnterToggleRecorder`     — Enter to start, Enter to stop
* :class:`HotkeyRecorder`          — push-to-talk on a single hot key
* :class:`DictateController`       — daemon with start/stop/quit keys

Each recorder owns its own thread/event loop; the CLI treats them
interchangeably because they share :meth:`record_one` -> ``np.ndarray``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np


class Recorder(ABC):
    """One-shot audio capture: returns one buffer per call."""

    @abstractmethod
    def record_one(self) -> np.ndarray:
        """Block until capture is complete; return a 1-D float32 buffer.

        Empty 1-D arrays signal "nothing was captured" — the caller
        should skip transcription but resume waiting. Used by both
        dictation and one-shot flows.
        """


__all__ = ["Recorder"]
