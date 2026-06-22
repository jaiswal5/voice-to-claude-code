"""Backward-compat shim for the original Tk setup script.

Re-exports the legacy module-level names so ``tests/test_setup_ui.py``
and old single-file scripts keep working without change.
"""

from __future__ import annotations

import sys

from voice_to_claude_code import settings as _settings_mod
from voice_to_claude_code.setup_ui import (  # noqa: F401
    BACKEND_CHOICES,
    LANGUAGE_CHOICES,
    MODEL_CHOICES,
    load_existing as _canonical_load_existing,
    main,
    run_setup_ui,
)
from voice_to_claude_code.settings import (  # noqa: F401
    DEFAULT_BACKEND,
    DEFAULT_COMPUTE_TYPE,
    DEFAULT_MODEL,
    DEFAULT_SETTINGS as DEFAULTS,           # historical name
)


# Local alias — tests monkey-patch this attribute.
SETTINGS_PATH = _settings_mod.SETTINGS_PATH


def _with_local_path(fn, *args, **kwargs):
    prev = _settings_mod.SETTINGS_PATH
    _settings_mod.SETTINGS_PATH = SETTINGS_PATH
    try:
        return fn(*args, **kwargs)
    finally:
        _settings_mod.SETTINGS_PATH = prev


def save(settings):
    """Historical name for ``save_settings`` with the local path."""
    return _with_local_path(_settings_mod.save_settings, settings)


def load_settings():
    return _with_local_path(_settings_mod.load_settings)


def load_existing():
    """Historical name for setup_ui's ``load_existing``; honours the
    shim's locally-monkey-patched ``SETTINGS_PATH`` attribute at call
    time so tests that ``monkeypatch.setattr(sui, "SETTINGS_PATH", ...)``
    observe exactly the same flow as a real user pointing the file
    elsewhere (e.g. a portable install on a USB stick).
    """
    return _with_local_path(_canonical_load_existing)


__all__ = [  # noqa: F401
    "BACKEND_CHOICES",
    "DEFAULT_BACKEND",
    "DEFAULT_COMPUTE_TYPE",
    "DEFAULT_MODEL",
    "DEFAULTS",
    "LANGUAGE_CHOICES",
    "MODEL_CHOICES",
    "SETTINGS_PATH",
    "load_existing",
    "load_settings",
    "main",
    "run_setup_ui",
    "save",
]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] if len(sys.argv) > 1 else None))
