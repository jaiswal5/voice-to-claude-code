"""Long-lived daemon recorder — start/stop/quit keys.

Designed to be launched via ``pythonw …`` so the daemon sits silently
in the background waiting for input — no console window, no CMD flash,
no manual command runs between cycles.

Keys:
    start_key — pressed to BEGIN recording (e.g. ``Insert``)
    end_key   — pressed to STOP recording and trigger
                transcribe + clipboard + Ctrl+V paste (e.g. ``Space``)
    quit_key  — pressed to terminate the daemon entirely
                (e.g. ``Delete``).

Auto-repeat: Windows fires key-down at ~30 Hz while a key is held.
The first START latches recording; repeats are ignored. The first END
releases; repeats are ignored.
"""

from __future__ import annotations

import sys
import threading

import numpy as np

from ..audio import DEFAULT_SAMPLE_RATE, make_input_stream
from ..status import emit_status
from .base import Recorder
from .hotkey import parse_hotkey


class DictateController(Recorder):
    """start/end/quit-keyed dictation loop."""

    def __init__(self, start_key: str, end_key: str, quit_key: str | None,
                 *, sample_rate: int | None = None,
                 sr: int | None = None,           # legacy kwarg — alias
                 device: int | None = None):
        # Legacy callers pass ``sr=``; the modern arg is ``sample_rate=``.
        # Whichever the caller supplied wins; default falls back to the
        # audio module's default.
        if sample_rate is None and sr is None:
            sample_rate = DEFAULT_SAMPLE_RATE
        elif sample_rate is None:
            sample_rate = sr
        self._start_obj = parse_hotkey(start_key)
        self._end_obj = parse_hotkey(end_key)
        self._quit_obj = parse_hotkey(quit_key) if quit_key else None
        self._sr = sample_rate
        self._device = device
        self._name = (start_key, end_key, quit_key)

        self._chunks: list[np.ndarray] = []
        self._lock = threading.Lock()
        self._state = {"recording": False, "quit_requested": False}
        self._start_event = threading.Event()
        self._end_event = threading.Event()

        self._listener = None
        self._start_listener()

    # -- public -------------------------------------------------------------

    @property
    def quit_requested(self) -> bool:
        return self._state["quit_requested"]

    # -- listening ---------------------------------------------------------

    def _start_listener(self) -> None:
        from pynput.keyboard import Listener  # noqa: PLC0415
        listener = Listener(on_press=self._on_press)
        listener.daemon = True
        self._listener = listener
        listener.start()

    def _on_press(self, k) -> bool | None:
        if self._quit_obj is not None and k == self._quit_obj:
            with self._lock:
                self._state["quit_requested"] = True
            self._end_event.set()
            emit_status("quitting")
            return False

        if k == self._start_obj:
            with self._lock:
                already = self._state["recording"]
                if not already:
                    self._state["recording"] = True
            if already:
                return None  # ignore auto-repeat START
            self._start_event.set()
            emit_status("recording")
            try:
                sys.stdout.write("\a[REC \xe2\x97\x89] start\n")
                sys.stdout.flush()
            except Exception:
                pass

        elif k == self._end_obj:
            with self._lock:
                was_recording = self._state["recording"]
                if was_recording:
                    self._state["recording"] = False
            if not was_recording:
                return None
            self._end_event.set()
            emit_status("transcribing")
            try:
                sys.stdout.write("[REC \xe2\x96\xac] stop \xe2\x86\x92 "
                                 "transcribing\n")
                sys.stdout.flush()
            except Exception:
                pass

        return None

    def _audio_callback(self, indata, frames, time_info, status) -> None:
        with self._lock:
            if self._state["recording"]:
                self._chunks.append(indata.copy().reshape(-1))

    # -- recorder API -------------------------------------------------------

    def record_one(self) -> np.ndarray:
        if not self._start_event.wait():
            return np.zeros(0, dtype=np.float32)
        self._start_event.clear()
        if self._state["quit_requested"]:
            return np.zeros(0, dtype=np.float32)

        self._chunks.clear()

        with make_input_stream(
            self._audio_callback,
            sample_rate=self._sr,
            device=self._device,
            blocksize=1024,
        ):
            self._end_event.wait()
            self._end_event.clear()

        if self._state["quit_requested"]:
            return np.zeros(0, dtype=np.float32)
        if not self._chunks:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(self._chunks)


__all__ = ["DictateController"]
