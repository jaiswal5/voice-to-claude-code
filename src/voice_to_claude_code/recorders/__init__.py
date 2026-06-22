"""Recorder flavours shipped out of the box.

* :class:`FixedDurationRecorder`     — N seconds, fixed
* :class:`EnterToggleRecorder`         — Enter to start, Enter to stop
* :class:`HotkeyRecorder`              — push-to-talk on a single key
* :class:`DictateController`           — start/stop/quit daemon
"""

from __future__ import annotations

from .base import Recorder
from .dictate import DictateController
from .enter import EnterToggleRecorder
from .fixed import FixedDurationRecorder
from .hotkey import HotkeyRecorder

__all__ = [
    "DictateController",
    "EnterToggleRecorder",
    "FixedDurationRecorder",
    "HotkeyRecorder",
    "Recorder",
]
