"""Listen for status events while the daemon runs.

`voice_to_claude_code.status.add_status_listener()` lets your code
react to every state transition the daemon emits:

    * "idle"        — daemon home, waiting for START key
    * "recording"   — START key fired, mic is open
    * "transcribing" — STOP key fired, Whisper is running
    * "quitting"    — QUIT key (or Ctrl-C) was triggered

Hooking these lets you drive a dashboard, an LED, or sound effects
without touching the daemon loop itself.

This example prints every state change to stdout. Press F9 to start,
F10 to stop+paste, F12 to quit.

    $ pip install -e .
    $ python examples/04_listen_to_status.py
    [ready] daemon online — F9 start / F10 stop+paste / F12 quit
    [event] recording
    [event] transcribing
    [event] idle
    [event] quitting
"""

from __future__ import annotations

import sys
import time

from voice_to_claude_code import add_status_listener
from voice_to_claude_code.recorders import DictateController


def main() -> int:
    events: list[str] = []

    def log(state: str) -> None:
        events.append(state)
        print(f"[event] {state}", flush=True)

    add_status_listener(log)
    ctrl = DictateController(
        "f9", "f10", "f12", sample_rate=16_000, device=None
    )
    print(
        "[ready] daemon online - F9 start / F10 stop+paste / F12 quit",
        flush=True,
    )
    try:
        while not ctrl.quit_requested:
            ctrl.record_one()
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        if ctrl._listener is not None:
            try:
                ctrl._listener.stop()
            except Exception:
                pass
    print(f"[event] quitting (cycle complete: {len(events)} transitions)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
