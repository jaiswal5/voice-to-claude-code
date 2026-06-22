"""Backward-compat shim — ``python voice_to_code.py`` still works.

Re-exports the historic submodule-level helpers so existing tests,
muscle-memory scripts, and integrations keep running unchanged. New
code should use ``vtc`` (the console script) or
``python -m voice_to_claude_code``.

A handful of helpers (``load_settings``, ``save_settings``,
``apply_settings_to_args``) are proxied through this module's local
``SETTINGS_PATH`` so existing pytest fixtures that monkey-patch
``v2c.SETTINGS_PATH`` keep working.
"""

from __future__ import annotations

import sys

from voice_to_claude_code import cli as _cli
from voice_to_claude_code import settings as _settings_mod
from voice_to_claude_code.audio import (  # noqa: F401
    list_input_devices,
    make_input_stream,
    record_blocking,
)
from voice_to_claude_code.cli import (  # noqa: F401
    _build_recorder,
    _process_audio,
    _run_cycle,
    _run_dictate_loop,
    build_parser,
    main,
)
from voice_to_claude_code.models_registry import (  # noqa: F401
    LANG_ALIASES,
    LANG_PROMPTS,
    NAME_TO_CODE,
    list_languages,
    list_supported_models,
    normalize_language,
)
from voice_to_claude_code.output import (  # noqa: F401
    emit_text,
    write_to_doc,
)
from voice_to_claude_code.recorders import (  # noqa: F401
    DictateController,
    EnterToggleRecorder      as record_enter,
    FixedDurationRecorder    as record_fixed,
    HotkeyRecorder           as record_hotkey,
)
from voice_to_claude_code.recorders.hotkey import parse_hotkey as _parse_hotkey
from voice_to_claude_code.settings import (  # noqa: F401
    DEFAULT_BACKEND,
    DEFAULT_COMPUTE_TYPE,
    DEFAULT_MODEL,
    DEFAULT_SETTINGS,
)
from voice_to_claude_code.status import (  # noqa: F401
    add_status_listener,
    emit_status as _emit_status,
    emit_status,
)


# Legacy attribute — old code expected ``v2c.sd.InputStream``. The new
# package imports sounddevice lazily inside ``audio.make_input_stream``;
# expose it here so tests that monkey-patch ``v2c.sd.InputStream`` still
# resolve to the same object the daemon will use at call time.
try:
    import sounddevice as sd  # noqa: F401
except Exception:  # pragma: no cover — sounddevice is an optional dep
    sd = None  # type: ignore[assignment]


# Local alias — tests monkey-patch this attribute to redirect to a
# temp file. The wrapper helpers below resolve it at call time so the
# patch is honored without touching the canonical module.
SETTINGS_PATH = _settings_mod.SETTINGS_PATH


def _with_local_path(fn, *args, **kwargs):
    """Swap ``settings.SETTINGS_PATH`` to ours, run ``fn``, restore."""
    prev = _settings_mod.SETTINGS_PATH
    _settings_mod.SETTINGS_PATH = SETTINGS_PATH
    try:
        return fn(*args, **kwargs)
    finally:
        _settings_mod.SETTINGS_PATH = prev


def load_settings():
    return _with_local_path(_settings_mod.load_settings)


def save_settings(s):
    return _with_local_path(_settings_mod.save_settings, s)


def apply_settings_to_args(args, defaults=None):
    """Compat entry — accepts the historical single-argument form."""
    return _with_local_path(_settings_mod.apply_settings_to_args, args, defaults)


__all__ = [  # noqa: F401
    "DEFAULT_BACKEND",
    "DEFAULT_COMPUTE_TYPE",
    "DEFAULT_MODEL",
    "DEFAULT_SETTINGS",
    "DictateController",
    "LANG_ALIASES",
    "LANG_PROMPTS",
    "NAME_TO_CODE",
    "SETTINGS_PATH",
    "_build_recorder",
    "_emit_status",
    "_parse_hotkey",
    "_process_audio",
    "_run_cycle",
    "_run_dictate_loop",
    "add_status_listener",
    "apply_settings_to_args",
    "build_parser",
    "emit_status",
    "emit_text",
    "list_input_devices",
    "list_languages",
    "list_supported_models",
    "load_settings",
    "main",
    "make_input_stream",
    "normalize_language",
    "record_blocking",
    "record_enter",
    "record_fixed",
    "record_hotkey",
    "save_settings",
    "sd",
    "write_to_doc",
]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
