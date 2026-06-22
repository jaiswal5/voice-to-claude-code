"""Persisted user settings for voice-to-claude-code.

Settings live at ``~/.voice_to_code_settings.json`` (path stub is
``SETTINGS_PATH`` so tests can monkeypatch it). The file is created on
first run by ``setup_ui.py``; later runs read it via
:meth:`load_settings` and layers it over :data:`DEFAULT_SETTINGS`.

Why ``json``: hand-editable by power users, forward-compatible with
new keys (we just overlay the dict on the defaults), and trivial to
diff when something breaks.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

#: Schema for free-form user overrides.
SettingsDict = dict[str, Any]

#: Default model. ``base.en`` is English-only but ~2x faster than
#: ``small.en`` and good enough for code dictation. Users who need a
#: different model flip ``model`` (or pick from setup_ui).
DEFAULT_MODEL = "base.en"

#: Default transcription backend.
DEFAULT_BACKEND = "faster-whisper"

#: Default CTranslate2 compute type. ``int8`` is the sweet spot for
#: CPU inference; users with a CUDA GPU frequently prefer ``float16``.
DEFAULT_COMPUTE_TYPE = "int8"

#: Path to the persisted settings JSON. Tests may monkeypatch.
SETTINGS_PATH: Path = Path.home() / ".voice_to_code_settings.json"

DEFAULT_SETTINGS: SettingsDict = {
    "model": DEFAULT_MODEL,
    "backend": DEFAULT_BACKEND,
    "language": "en",
    "compute_type": DEFAULT_COMPUTE_TYPE,
    "start_key": "insert",
    "end_key": "space",
    "quit_key": "delete",
    "device": None,
    "initial_prompt": "",
    "hotwords": "",
}


def load_settings() -> SettingsDict:
    """Return effective settings: persisted file overlaid on defaults.

    A corrupt or unreadable file falls back to defaults rather than
    raising — settings are advisory, never load-bearing.
    """
    out = dict(DEFAULT_SETTINGS)
    try:
        if SETTINGS_PATH.exists():
            with SETTINGS_PATH.open("r", encoding="utf-8") as fh:
                persisted = json.load(fh)
            if isinstance(persisted, dict):
                out.update(persisted)
    except (OSError, json.JSONDecodeError) as exc:
        print(
            f"[settings] could not read {SETTINGS_PATH}: {exc}",
            file=sys.stderr, flush=True,
        )
    return out


def save_settings(settings: SettingsDict) -> None:
    """Persist the supplied settings dict to ``SETTINGS_PATH``.

    Best-effort: failures are logged, not raised, because settings
    persistence is a UX nicety — losing one launch's choices to a
    transient disk error should never crash the daemon.
    """
    try:
        SETTINGS_PATH.write_text(
            json.dumps(settings, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        print(f"[settings] saved to {SETTINGS_PATH}",
              file=sys.stderr, flush=True)
    except OSError as exc:
        print(f"[settings] failed to save {SETTINGS_PATH}: {exc}",
              file=sys.stderr, flush=True)


def apply_settings_to_args(args: Any, defaults: dict[str, Any] | None = None) -> None:
    """Fill in any args flag that is still at argparse's default value.

    Mutates ``args`` in place. The comparison to argparse defaults
    works because parser defaults represent "user did not pass an
    explicit value". Explicit CLI flags always win.

    ``defaults`` is the argparse parser's ``default=`` map — the only
    robust way to know whether the user actually passed a value.
    Passes ``DEFAULT_SETTINGS`` keys when omitted (covers every flag
    the package's own CLI registers).

    A field is treated as "unset" if its current value equals the
    declared default *or* it's ``None`` while ``defaults`` says a
    concrete default exists. The latter case matters for CLI flags
    like ``--start-key`` whose argparse default is ``None``
    (single-shot safe) but in :data:`DEFAULT_SETTINGS` defaults to
    ``"insert"`` (sensible daemon hotkey). Without this rule, stored
    daemon keys would never be restored on the next launch.
    """
    if defaults is None:
        defaults = dict(DEFAULT_SETTINGS)
    s = load_settings()
    for key, default_value in defaults.items():
        if key not in s:
            continue
        current = getattr(args, key, None)
        is_unset = (
            current == default_value
            or (current is None and default_value is not None)
        )
        if is_unset:
            setattr(args, key, s[key])


__all__ = [
    "DEFAULT_BACKEND",
    "DEFAULT_COMPUTE_TYPE",
    "DEFAULT_MODEL",
    "DEFAULT_SETTINGS",
    "SETTINGS_PATH",
    "SettingsDict",
    "apply_settings_to_args",
    "load_settings",
    "save_settings",
]
