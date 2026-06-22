"""Pub/sub hook for daemon lifecycle state.

The daemon emits four states:

* ``"idle"``          — back to waiting for START
* ``"recording"``     — START latched; audio is being captured
* ``"transcribing"``  — END released; Whisper decoding
* ``"quitting"``      — quit key pressed; shutting down

Listeners are called from whichever thread triggered the event. They
MUST be thread-safe.

Same callable may be registered multiple times — each registration
listens independently. There is no remove listener (process lifetime
matches the daemon's).
"""

from __future__ import annotations

import sys
import threading
from typing import Callable

ListenerFn = Callable[[str], None]

_LOCK = threading.Lock()
_LISTENERS: list[ListenerFn] = []


def add_status_listener(fn: ListenerFn) -> None:
    """Register ``fn`` to receive daemon lifecycle states."""
    with _LOCK:
        _LISTENERS.append(fn)


def emit_status(state: str) -> None:
    """Fire ``state`` to every registered listener.

    Listener exceptions are caught and logged — a misbehaving tray
    MUST NOT crash the daemon.
    """
    with _LOCK:
        listeners = list(_LISTENERS)
    for fn in listeners:
        try:
            fn(state)
        except Exception as exc:  # noqa: BLE001
            try:
                print(
                    f"[status] listener raised {exc!r} on state={state!r}",
                    file=sys.stderr, flush=True,
                )
            except Exception:
                pass


__all__ = ["ListenerFn", "add_status_listener", "emit_status"]
