"""First-run setup UI for voice-to-claude-code.

Launched automatically on the very first run (when settings JSON does
not exist) or on demand via ``vtc --setup``. Builds a small Tk window
with radio buttons for the Whisper model, a dropdown for language,
and three Entry boxes for the global hotkeys.

Why a Tk window:
    pynput-only tools (no console) cannot show a stdin prompt while
    running under ``pythonw.exe``. Tkinter ships with the Python
    stdlib and works fine under pythonw — it draws its own window
    into the user's interactive session.

Why persistence at all:
    The daemon's CLI defaults are good first-time choices, but most
    users tweak the model (or remap hotkeys) at least once. Saving
    these tweaks in :data:`~voice_to_claude_code.settings.SETTINGS_PATH`
    lets the .bat launcher stay tiny (no giant arg list) while still
    remembering user intent across runs.
"""

from __future__ import annotations

import json
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from typing import Optional

from .models_registry import MODELS as _REGISTRY_MODELS
from .settings import DEFAULT_SETTINGS, save_settings


# Curated UI menu — bundled but smaller than the full registry so the
# window fits comfortably. Power users can change ``--model`` later.
MODEL_CHOICES: list[tuple[str, str]] = [
    (m.slug, f"{m.slug}: {m.blurb} (~{m.size_mib} MiB, "
              f"{'English-only' if m.english_only else 'multilingual'})")
    for m in _REGISTRY_MODELS
]


LANGUAGE_CHOICES = [
    ("en",  "English"),
    ("ne",  "Nepali"),
    ("hi",  "Hindi"),
    ("mr",  "Marathi"),
    ("bn",  "Bengali"),
    ("or",  "Odia"),
    ("ta",  "Tamil"),
    ("te",  "Telugu"),
    ("zh",  "Chinese"),
    ("ja",  "Japanese"),
    ("ko",  "Korean"),
    ("es",  "Spanish"),
    ("fr",  "French"),
    ("de",  "German"),
    ("auto", "Auto-detect (slower)"),
]


BACKEND_CHOICES = [
    ("faster-whisper",  "faster-whisper — RECOMMENDED (CTranslate2, CPU/GPU)"),
    ("openai-whisper",  "openai-whisper — reference PyTorch impl "
                        "[requires pip install voice-to-claude-code[openai]]"),
    ("mlx-whisper",     "mlx-whisper — Apple Silicon native "
                        "[requires pip install voice-to-claude-code[mlx]]"),
]


def load_existing() -> dict[str, object]:
    """Read the persisted JSON if present, falling back to defaults.

    Resolves the settings path lazily through :mod:`settings` so tests
    that monkey-patch ``settings.SETTINGS_PATH`` (or the equivalent
    shim attribute) at runtime see the same flow as a real user
    pointing the file elsewhere — important for portable installs
    on USB sticks, CI artefacts, etc.
    """
    from .settings import SETTINGS_PATH as _PATH  # late-bound — honour monkeypatch
    out = dict(DEFAULT_SETTINGS)
    if _PATH.exists():
        try:
            persisted = json.loads(_PATH.read_text(encoding="utf-8"))
            if isinstance(persisted, dict):
                out.update({k: v for k, v in persisted.items()
                            if v is not None})
        except (OSError, json.JSONDecodeError):
            pass
    return out


def run_setup_ui(root: Optional[tk.Tk] = None) -> dict[str, object]:
    """Open the Tk dialog, block until Apply is pressed, return selections."""
    if root is None:
        root = tk.Tk()
    root.title("Voice-to-Claude-Code — First-time Setup")
    root.geometry("640x500")
    root.minsize(640, 500)

    existing = load_existing()

    # ----- model radio buttons -----
    model_var = tk.StringVar(value=existing.get("model", DEFAULT_SETTINGS["model"]))
    model_frame = ttk.LabelFrame(root, text="Whisper model", padding=10)
    model_frame.pack(fill="x", padx=12, pady=(12, 6))
    model_inner = ttk.Frame(model_frame)
    model_inner.pack(fill="x")
    for i, (name, blurb) in enumerate(MODEL_CHOICES):
        ttk.Radiobutton(model_inner, text=blurb, variable=model_var,
                        value=name).grid(row=i, column=0, sticky="w", pady=2)

    # ----- backend dropdown -----
    backend_frame = ttk.LabelFrame(root, text="Backend", padding=10)
    backend_frame.pack(fill="x", padx=12, pady=6)
    backend_var = tk.StringVar(
        value=existing.get("backend", DEFAULT_SETTINGS["backend"]))
    backend_combo = ttk.Combobox(
        backend_frame,
        textvariable=backend_var,
        values=[f"{code} — {name}" for code, name in BACKEND_CHOICES],
        state="readonly",
    )
    backend_combo.pack(fill="x")

    # ----- language + hotkeys side by side -----
    controls = ttk.Frame(root)
    controls.pack(fill="x", padx=12, pady=6)

    lang_frame = ttk.LabelFrame(controls, text="Language", padding=8)
    lang_frame.grid(row=0, column=0, sticky="ew", padx=(0, 6))
    lang_var = tk.StringVar(value=existing.get("language", "en"))
    lang_combo = ttk.Combobox(
        lang_frame,
        textvariable=lang_var,
        values=[f"{code} — {name}" for code, name in LANGUAGE_CHOICES],
        state="readonly",
    )
    lang_combo.pack(fill="x")

    key_frame = ttk.LabelFrame(controls, text="Hotkeys (pynput Key names)",
                               padding=8)
    key_frame.grid(row=0, column=1, sticky="ew", padx=(6, 0))

    def _key_entry_row(parent, label, attr, default):
        ttk.Label(parent, text=label + ":").grid(row=attr, column=0, sticky="e")
        var = tk.StringVar(value=str(existing.get(attr, default)))
        e = ttk.Entry(parent, textvariable=var, width=14)
        e.grid(row=attr, column=1, sticky="w", padx=(6, 0), pady=2)
        return var

    start_var = _key_entry_row(key_frame, "Start", "start_key", "insert")
    end_var   = _key_entry_row(key_frame, "Stop",  "end_key",  "space")
    quit_var  = _key_entry_row(key_frame, "Quit",  "quit_key", "delete")

    controls.columnconfigure(0, weight=1)
    controls.columnconfigure(1, weight=1)

    button_frame = ttk.Frame(root)
    button_frame.pack(fill="x", padx=12, pady=(12, 12), side="bottom")

    result: dict[str, object] = {}

    def _on_apply():
        lang_raw = lang_var.get()
        lang_code = lang_raw.split(" — ", 1)[0].strip()
        backend_raw = backend_var.get()
        backend_code = backend_raw.split(" — ", 1)[0].strip()
        result.update({
            "model":     model_var.get(),
            "backend":   backend_code,
            "language":  lang_code,
            "start_key": start_var.get().strip().lower(),
            "end_key":   end_var.get().strip().lower(),
            "quit_key":  quit_var.get().strip().lower(),
        })
        try:
            save_settings(result)
        except OSError as exc:
            print(f"[setup] failed to save settings: {exc}",
                  file=sys.stderr, flush=True)
        root.destroy()

    def _on_cancel():
        root.destroy()

    ttk.Button(button_frame, text="Cancel",
               command=_on_cancel).pack(side="right", padx=(8, 0))
    ttk.Button(button_frame, text="Apply",
               command=_on_apply).pack(side="right")

    root.mainloop()
    if not result:
        result = dict(DEFAULT_SETTINGS)
    return result


def main(argv=None) -> int:
    settings = run_setup_ui()
    print(json.dumps(settings, indent=2, sort_keys=True))
    return 0


__all__ = ["run_setup_ui", "main"]


if __name__ == "__main__":
    sys.exit(main())
