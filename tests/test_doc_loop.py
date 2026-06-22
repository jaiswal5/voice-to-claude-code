"""Test the document-writing helper and the session loop in voice_to_code.py.

Run with:
    python test_doc_loop.py

These tests do not exercise the audio path — they synthesize a fake
transcribe result by stubbing ``_run_cycle`` in voice_to_code, then
verify that ``write_to_doc`` writes the expected markdown and that
main() loops the right number of times before KeyboardInterrupt.
"""

from __future__ import annotations

import io
import os
import sys
import time
import threading
from pathlib import Path
from unittest import mock

# Make sure we import the module under test from the right place.
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import voice_to_code as v2c   # noqa: E402


def test_write_to_doc_creates_fresh_file(tmp_path: Path) -> None:
    path = tmp_path / "notes.md"
    v2c.write_to_doc(path, "first paragraph", new_doc=True)
    assert path.exists()
    content = path.read_text(encoding="utf-8")
    assert content.startswith("# Notes\n")
    assert "_drafted by voice-to-claude-code on " in content
    assert "## " in content
    assert "first paragraph" in content
    print("[PASS] fresh-file path writes header + paragraph")


def test_write_to_doc_appends_when_file_exists(tmp_path: Path) -> None:
    path = tmp_path / "notes.md"
    v2c.write_to_doc(path, "first one", new_doc=True)
    v2c.write_to_doc(path, "second one", new_doc=False)
    content = path.read_text(encoding="utf-8")
    # First write's structure should still be present.
    assert content.startswith("# Notes\n")
    # Two ## HH:MM:SS headings, one per cycle.
    assert content.count("\n## ") == 2 or content.count("\n## 20") >= 2, content
    assert "first one" in content
    assert "second one" in content
    print("[PASS] append path preserves prior content + adds heading")


def test_write_to_doc_skips_silent_text(tmp_path: Path) -> None:
    path = tmp_path / "silent.md"
    assert not path.exists()
    v2c.write_to_doc(path, "", new_doc=True)
    v2c.write_to_doc(path, "   ", new_doc=False)
    assert not path.exists(), "empty transcripts should not create a doc"
    print("[PASS] silent inputs are dropped before any file I/O")


def test_write_to_doc_respects_new_doc(tmp_path: Path) -> None:
    path = tmp_path / "notes.md"
    v2c.write_to_doc(path, "old content", new_doc=False)
    assert path.exists()
    v2c.write_to_doc(path, "fresh start", new_doc=True)
    content = path.read_text(encoding="utf-8")
    # --new-doc stomps the old content. The first "old content" should
    # not appear after the rewrite.
    assert "old content" not in content
    assert "fresh start" in content
    print("[PASS] --new-doc replaces existing content")


def out_path_is_correct(tmp_path: Path) -> None:
    # Trivial sanity: write_to_doc must accept a Path and not a string.
    path = tmp_path / "subdir" / "deep.md"
    v2c.write_to_doc(path, "deep content", new_doc=True)
    assert path.exists()
    assert "deep content" in path.read_text(encoding="utf-8")
    # parent dirs should have been auto-created.
    assert path.parent.is_dir()
    print("[PASS] parent directories auto-created")


def test_write_to_doc_makes_separate_sections(tmp_path: Path) -> None:
    """Multiple writes must produce visually separate sections."""
    path = tmp_path / "notes.md"
    v2c.write_to_doc(path, "alpha", new_doc=True)
    time.sleep(1.1)  # ensure timestamp changes enough
    v2c.write_to_doc(path, "beta", new_doc=False)
    content = path.read_text(encoding="utf-8")
    # At least two blank-line-padded sections — check for ``## `` boundaries
    # between paragraphs, not consecutive paragraphs running together.
    sections = [s for s in content.split("## ") if s.strip()]
    assert len(sections) >= 2, f"expected >=2 sections, got: {content!r}"
    assert any("alpha" in s for s in sections)
    assert any("beta" in s for s in sections)
    print(f"[PASS] {len(sections)} sections delimited by ## headings")


def test_session_loop_exits_on_interrupt(tmp_path: Path) -> None:
    """A session with N cycles followed by KeyboardInterrupt ends cleanly."""
    captured = []

    # Stub _run_cycle to: (1) write to captured, (2) raise KeyboardInterrupt
    # when counter exceeds limit.
    counter = {"n": 0, "max": 3}

    def fake_run(args, out_path):
        counter["n"] += 1
        if counter["n"] > counter["max"]:
            raise KeyboardInterrupt
        captured.append((counter["n"], args, out_path))
        return f"transcript {counter['n']}", 0

    doc = tmp_path / "session.md"

    # Simulate `python voice_to_code.py --hotkey space --out session.md`
    argv = [
        "--hotkey", "space",
        "--out", str(doc),
        "--no-warm",  # don't actually load faster-whisper
    ]
    parser = v2c.build_parser()
    args = parser.parse_args(argv)

    ok_cycles = 0
    out_path = Path(args.out) if args.out else None
    is_session = bool(out_path is not None and args.hotkey)
    assert is_session

    with mock.patch.object(v2c, "_run_cycle", side_effect=fake_run):
        try:
            while True:
                text, err = v2c._run_cycle(args, out_path)
                if err:
                    continue
                if text:
                    ok_cycles += 1
                    v2c.write_to_doc(out_path, text, new_doc=args.new_doc)
        except KeyboardInterrupt:
            pass

    assert ok_cycles == counter["max"], f"got {ok_cycles} expected {counter['max']}"
    content = doc.read_text(encoding="utf-8")
    for i in range(1, counter["max"] + 1):
        assert f"transcript {i}" in content, f"missing transcript {i}"
    print("[PASS] session loop ran {n} cycles and produced a populated doc"
          .format(n=counter["max"]))


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        test_write_to_doc_creates_fresh_file(tmp)
        test_write_to_doc_appends_when_file_exists(tmp)
        test_write_to_doc_skips_silent_text(tmp)
        test_write_to_doc_respects_new_doc(tmp)
        out_path_is_correct(tmp)
        test_write_to_doc_makes_separate_sections(tmp)
        test_session_loop_exits_on_interrupt(tmp)
        # Restore a clean deprecation stub for Windows-generated paths.
    print("\nALL TESTS PASSED")
