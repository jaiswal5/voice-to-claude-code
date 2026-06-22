"""Minimal "hello, world" — transcribe one file from disk.

The smallest possible program that exercises the public API. Useful as
a sanity check after installing the package and pinning a model:

    $ python examples/01_transcribe_a_file.py recording.wav
    hello and welcome to the demo

Run after `pip install voice-to-claude-code`.
"""

from __future__ import annotations

import sys
from pathlib import Path

from voice_to_claude_code import transcribe_file


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python 01_transcribe_a_file.py path/to/audio.wav",
              file=sys.stderr)
        return 2
    path = Path(argv[1])
    if not path.exists():
        print(f"[err] {path} does not exist", file=sys.stderr)
        return 2

    # transcribe_file() reads the WAV, resamples to 16 kHz mono, sends
    # it to faster-whisper (the default backend), and returns the
    # joined transcript string.
    text = transcribe_file(path, model="base.en", language="en")
    print(text, end="" if text.endswith("\n") else "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
