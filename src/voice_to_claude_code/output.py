"""Output channels: clipboard, simulated Ctrl+V, stdout, markdown doc."""

from __future__ import annotations

import sys
import time
from pathlib import Path


# ---------------------------------------------------------------------------
# Clipboard / paste
# ---------------------------------------------------------------------------

def emit_text(text: str, *, copy_to_clipboard: bool,
              paste_into_active: bool, print_stdout: bool) -> None:
    """Send ``text`` to whichever channels the caller enabled.

    Order is clipboard → paste → stdout. Failures are logged + skipped;
    we never want ``pyperclip`` or ``pynput`` errors to lose the
    transcript (the upstream caller still has ``text`` to write to a
    file, retry, etc.).
    """
    if not text:
        print("[emit] empty transcript — nothing to deliver",
              file=sys.stderr)
        return

    if copy_to_clipboard:
        try:
            import pyperclip  # noqa: PLC0415
            pyperclip.copy(text)
            print(f"[clip] copied {len(text)} chars to clipboard",
                  file=sys.stderr)
        except Exception as exc:  # noqa: BLE001
            print(f"[clip] failed: {exc}", file=sys.stderr)

    if paste_into_active:
        try:
            from pynput.keyboard import Controller, Key  # noqa: PLC0415
            ctrl = Controller()
            with ctrl.pressed(Key.ctrl):
                ctrl.tap("v")
            print("[paste] sent Ctrl+V to the active window",
                  file=sys.stderr)
        except Exception as exc:  # noqa: BLE001
            print(f"[paste] failed: {exc}", file=sys.stderr)
            print("[note] text is still on the clipboard — "
                  "Ctrl+V manually", file=sys.stderr)

    if print_stdout:
        print(text)


# ---------------------------------------------------------------------------
# Markdown doc writer
# ---------------------------------------------------------------------------

def write_to_doc(path: Path, text: str, *, new_doc: bool) -> None:
    """Append one transcript as a markdown paragraph to ``path``.

    Designed to be called every dictation cycle. Each cycle writes a
    ``## HH:MM:SS`` heading followed by the paragraph text, blank-line
    padded so sections do not run into each other. Silent / empty
    transcripts are skipped so the file does not fill with metadata-
    only blocks.

    The first write to a non-existent file (or any write when
    ``new_doc=True``) inserts a markdown title plus an italic
    'drafted on YYYY-MM-DD HH:MM' subtitle. Subsequent writes just
    append ``## HH:MM:SS`` + paragraph.
    """
    if not text.strip():
        # Skip empty content so the file does not fill with bare
        # timestamp headings on every silent gesture press.
        return
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    paragraph = text.strip()
    nl = chr(10)

    if new_doc or not path.exists():
        title = path.stem.replace("_", " ").replace("-", " ").title()
        drafted = time.strftime("%Y-%m-%d %H:%M")
        body = nl.join([
            f"# {title}",
            "",
            f"_drafted by voice-to-claude-code on {drafted}_",
            "",
            f"## {ts}",
            "",
            paragraph,
            "",
        ])
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body + nl, encoding="utf-8")
            print(f"[doc] wrote {path}", file=sys.stderr)
        except OSError as exc:
            print(f"[doc] failed to write {path}: {exc}", file=sys.stderr)
        return

    block = nl.join([
        f"## {ts}",
        "",
        paragraph,
        "",
        "",
    ])
    try:
        with path.open("a", encoding="utf-8") as fh:
            fh.write(block)
        print(f"[doc] appended {len(paragraph)} chars to {path}",
              file=sys.stderr)
    except OSError as exc:
        print(f"[doc] failed to append {path}: {exc}", file=sys.stderr)


__all__ = ["emit_text", "write_to_doc"]
