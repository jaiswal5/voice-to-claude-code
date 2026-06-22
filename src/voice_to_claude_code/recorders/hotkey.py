"""Push-to-talk on a single held key.

``python -m voice_to_claude_code --hotkey f5`` — hold F5 to record,
release to stop. Caps each capture at ``max_seconds`` for safety.

The audio stream opens **on first press** rather than at script start.
On Windows + MME, a stream that sits idle for many seconds before
recording begins can suffer captured-signal attenuation; deferring
stream opening defeats that and gives a clean gain on the first chunk.
"""

from __future__ import annotations

import sys
import threading
import time

import numpy as np

from ..audio import DEFAULT_SAMPLE_RATE, make_input_stream
from .base import Recorder


def parse_hotkey(name: str):
    """Translate ``'f5'`` / ``'space'`` / ``'a'`` to a pynput key."""
    from pynput.keyboard import Key, KeyCode  # noqa: PLC0415
    n = name.strip().lower()
    if hasattr(Key, n):
        return getattr(Key, n)
    if len(n) == 1:
        return KeyCode.from_char(n)
    raise ValueError(
        f"unknown hotkey {name!r}; pass a pynput Key name "
        f"(e.g. f5, space, enter) or a single character (e.g. r)"
    )


class HotkeyRecorder(Recorder):
    """Single-key push-to-talk — used by ``--hotkey`` mode."""

    def __init__(self, key_name: str, *,
                 sample_rate: int = DEFAULT_SAMPLE_RATE,
                 device: int | None = None,
                 max_seconds: float = 60.0,
                 wait_seconds: float | None = None):
        self._key = parse_hotkey(key_name)
        self._sr = sample_rate
        self._device = device
        self._max_seconds = max_seconds
        self._wait_seconds = wait_seconds
        self._name = key_name

    def record_one(self) -> np.ndarray:
        from pynput.keyboard import Listener  # noqa: PLC0415

        chunks: list[np.ndarray] = []
        state = {"running": False, "saw_press": False}
        lock = threading.Lock()
        on_press_event = threading.Event()
        on_release_event = threading.Event()

        def audio_callback(indata, frames, time_info, status):
            with lock:
                if state["running"]:
                    chunks.append(indata.copy().reshape(-1))

        if self._wait_seconds is None:
            print(
                f"[hotkey] press and HOLD {self._name!r} to record; "
                f"release to stop. Safety cap {self._max_seconds:.0f}s "
                f"while recording.",
                file=sys.stderr, flush=True,
            )
        else:
            print(
                f"[hotkey] press and HOLD {self._name!r} to record; "
                f"release to stop. Wait cap {self._wait_seconds:.0f}s, "
                f"recording cap {self._max_seconds:.0f}s.",
                file=sys.stderr, flush=True,
            )

        def on_press(k):
            if k == self._key:
                already = False
                with lock:
                    # Auto-repeat: Windows fires key-down repeatedly
                    # while the user holds a key. Only the FIRST press
                    # should latch recording.
                    if state["running"]:
                        already = True
                    else:
                        state["running"] = True
                        state["saw_press"] = True
                        chunks.clear()
                if already:
                    return
                on_press_event.set()
                sys.stdout.write("\a[REC] ●\n")
                sys.stdout.flush()

        def on_release(k):
            if k == self._key:
                released_now = False
                with lock:
                    if not state["running"]:
                        pass
                    else:
                        state["running"] = False
                        released_now = True
                if not released_now:
                    return
                on_release_event.set()
                sys.stdout.write("[REC] ■  transcribing... \n")
                sys.stdout.flush()
                return False

        def listener_main():
            with Listener(on_press=on_press, on_release=on_release) as listener:
                listener.join()

        listener_thread = threading.Thread(target=listener_main, daemon=True)
        listener_thread.start()

        saw_press = on_press_event.wait(timeout=self._wait_seconds)
        if not saw_press:
            print(
                f"[hotkey] no press received within "
                f"{self._wait_seconds:.0f}s — giving up.",
                flush=True,
            )
            return np.zeros(0, dtype=np.float32)

        with make_input_stream(
            audio_callback,
            sample_rate=self._sr,
            device=self._device,
            blocksize=1024,
        ):
            finished = on_release_event.wait(timeout=self._max_seconds)
            if not finished:
                print(
                    f"\n[hotkey] max-seconds reached ({self._max_seconds:.0f}s) "
                    f"— auto-stopping",
                    flush=True,
                )
                with lock:
                    state["running"] = False

        print()
        if not chunks:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(chunks)


__all__ = ["HotkeyRecorder", "parse_hotkey"]
