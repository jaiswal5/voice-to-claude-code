"""Tests for the persisted settings layer + setup_ui standalone helpers.

These tests avoid running the Tk UI directly (which would block on
the user's mainloop) by exercising only the JSON helpers. The Tk
window itself is verified visually via ``python setup_ui.py``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import setup_ui as sui
import voice_to_code as v2c


def test_setup_ui_defaults_match_voice_to_code():
    """Both modules agree on defaults so users don't get surprised."""
    assert sui.DEFAULTS["model"] == v2c.DEFAULT_SETTINGS["model"]
    assert sui.DEFAULTS["end_key"] == v2c.DEFAULT_SETTINGS["end_key"]
    assert sui.DEFAULTS["quit_key"] == v2c.DEFAULT_SETTINGS["quit_key"]
    # Settings file path is the same so a save in either module
    # round-trips through the other.
    assert sui.SETTINGS_PATH == v2c.SETTINGS_PATH
    print("[PASS] setup_ui defaults match voice_to_code settings")


def test_load_existing_returns_defaults_without_file(tmp_path, monkeypatch):
    """With the settings file absent, load_existing yields defaults."""
    monkeypatch.setattr(sui, "SETTINGS_PATH", tmp_path / "missing.json")
    loaded = sui.load_existing()
    assert loaded == sui.DEFAULTS, loaded
    print("[PASS] load_existing falls back to defaults when no file")


def test_load_existing_merges_persisted_choices(tmp_path, monkeypatch):
    """Persisted overrides win; un-set keys retain default values."""
    settings_path = tmp_path / "settings.json"
    settings_path.write_text(
        json.dumps({"model": "small.en", "start_key": "f13"}),
        encoding="utf-8",
    )
    monkeypatch.setattr(sui, "SETTINGS_PATH", settings_path)
    loaded = sui.load_existing()
    assert loaded["model"] == "small.en"
    assert loaded["start_key"] == "f13"
    # Other keys retain defaults.
    assert loaded["end_key"] == sui.DEFAULTS["end_key"]
    assert loaded["quit_key"] == sui.DEFAULTS["quit_key"]
    print("[PASS] load_existing merges with defaults")


def test_load_existing_recovers_from_corrupt_json(tmp_path, monkeypatch):
    """A corrupted JSON file is replaced silently — UX > strictness."""
    bad = tmp_path / "settings.json"
    bad.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(sui, "SETTINGS_PATH", bad)
    loaded = sui.load_existing()
    assert loaded == sui.DEFAULTS, loaded
    print("[PASS] load_existing survives a corrupt settings file")


def test_save_persists_json_atomically(tmp_path, monkeypatch):
    """save() writes valid JSON with sorted keys (helps diff inspection)."""
    target = tmp_path / "settings.json"
    monkeypatch.setattr(sui, "SETTINGS_PATH", target)
    sui.save({"model": "tiny.en", "end_key": "f10"})
    assert target.exists()
    persisted = json.loads(target.read_text(encoding="utf-8"))
    assert persisted["model"] == "tiny.en"
    # Sorted keys: end_key < model alphabetically.
    raw = target.read_text(encoding="utf-8")
    assert raw.index('"end_key"') < raw.index('"model"')
    print("[PASS] save() persists JSON, alphabetically sorted")


def test_voice_to_code_settings_round_trip(tmp_path, monkeypatch):
    """write+read via voice_to_code helpers keeps full state."""
    target = tmp_path / "v2c.json"
    monkeypatch.setattr(v2c, "SETTINGS_PATH", target)
    v2c.save_settings({"model": "small.en", "language": "ne",
                       "start_key": "insert"})
    loaded = v2c.load_settings()
    assert loaded["model"] == "small.en"
    assert loaded["language"] == "ne"
    assert loaded["start_key"] == "insert"
    print("[PASS] voice_to_code save/load round-trip preserves choices")


def test_apply_settings_to_args_fills_only_unset_fields():
    """apply_settings_to_args mutates only args at argparse defaults."""
    saved = {
        "model": "medium.en",
        "language": "ne",
        "start_key": "f13",
        "end_key": "f10",
        "quit_key": "scroll_lock",
        "compute_type": "int8",
    }
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "settings.json"
        target.write_text(json.dumps(saved), encoding="utf-8")
        v2c.SETTINGS_PATH = target
        try:
            # Build args explicitly with argparse defaults — applying
            # settings should mutate them to the persisted values.
            args = v2c.build_parser().parse_args([])
            v2c.apply_settings_to_args(args)
            assert args.model == "medium.en"
            assert args.language == "ne"
            assert args.start_key == "f13"
            assert args.end_key == "f10"
            assert args.quit_key == "scroll_lock"
        finally:
            v2c.SETTINGS_PATH = Path.home() / ".voice_to_code_settings.json"
    print("[PASS] apply_settings_to_args fills unset fields from file")


def test_apply_settings_respects_explicit_user_choice():
    """If the user passed --model tiny.en explicitly, it must NOT be
    overwritten by settings even if settings has a different model."""
    saved = {"model": "medium.en", "quit_key": "delete"}
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "settings.json"
        target.write_text(json.dumps(saved), encoding="utf-8")
        v2c.SETTINGS_PATH = target
        try:
            args = v2c.build_parser().parse_args(["--model", "tiny.en"])
            v2c.apply_settings_to_args(args)
            assert args.model == "tiny.en"
            assert args.quit_key == "delete"
        finally:
            v2c.SETTINGS_PATH = Path.home() / ".voice_to_code_settings.json"
    print("[PASS] explicit --model beats settings fallback")


def test_quit_key_default_is_delete():
    """The argparse default for --quit-key is 'delete' (was 'f12').

    This regression test catches accidental reverts of the change
    that fixed the OEM-backlight conflict on DELL laptops.
    """
    parser = v2c.build_parser()
    args = parser.parse_args([])
    assert args.quit_key == "delete", (
        f"quit_key default must remain 'delete'; got {args.quit_key!r}"
    )
    print("[PASS] default --quit-key is 'delete'")


if __name__ == "__main__":
    test_setup_ui_defaults_match_voice_to_code()
    test_load_existing_returns_defaults_without_file()
    test_load_existing_merges_persisted_choices()
    test_load_existing_recovers_from_corrupt_json()
    test_save_persists_json_atomically()
    test_voice_to_code_settings_round_trip()
    test_apply_settings_to_args_fills_only_unset_fields()
    test_apply_settings_respects_explicit_user_choice()
    test_quit_key_default_is_delete()
    print("\nALL SETUP TESTS PASSED")
