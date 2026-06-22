"""Enter-to-start, Enter-to-stop recorder.

Used as ``python -m voice_to_claude_code --enter``. Capture happens
in a worker thread so the second Enter can interrupt promptly.
"""

from __future__ import annotations

import threading
import time

import numpy as np

from ..audio import DEFAULT_SAMPLE_RATE
from .base import Recorder


class EnterToggleRecorder(Recorder):
    """Press Enter to start, Enter to stop."""

    def __init__(self, *, sample_rate: int = DEFAULT_SAMPLE_RATE,
                 device: int | None = None):
        self._sr = sample_rate
        self._device = device

    def record_one(self) -> np.ndarray:
        import sounddevice as sd  # noqa: PLC0415
        chunk_sec = 0.1
        chunk_size = int(chunk_sec * self._sr)
        chunks: list[np.ndarray] = []
        state = {"running": False, "stop": False}
        lock = threading.Lock()

        def worker() -> None:
            sd.default.samplerate = self._sr
            stream = sd.InputStream(
                samplerate=self._sr, channels=1, dtype="float32",
                device=self._device, blocksize=chunk_size,
            )
            stream.start()
            try:
                while True:
                    with lock:
                        if state["stop"]:
                            break
                    if state["running"]:
                        chunk, _ = stream.read(chunk_size)
                        chunks.append(chunk.reshape(-1).copy())
                    else:
                        time.sleep(0.05)
            finally:
                stream.stop()
                stream.close()

        def wait_for_enter() -> None:
            input("[mic] press Enter to start recording...")
            with lock:
                state["running"] = True
            print("[mic] recording — press Enter to stop...",
                  file=__import__("sys").stderr, flush=True)
            input()
            with lock:
                state["running"] = False
            time.sleep(0.1)
            with lock:
                state["stop"] = True

        t = threading.Thread(target=worker, daemon=True)
        t.start()
        wait_for_enter()
        t.join(timeout=15.0)
        if not chunks:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(chunks)


__all__ = ["EnterToggleRecorder"]
