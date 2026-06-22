"""Preload a Whisper model once and reuse it.

`transcribe_file()` and `transcribe_array()` internally shell out to
the transcriber registry, which caches the loaded model across calls.
This file demonstrates the same property with explicit control:

  * :func:`voice_to_claude_code.transcribers.get_transcriber`
    returns a backend instance with `.warm_up()` and `.transcribe()`.
  * You can keep the instance alive in your own code and pass audio to
    it — useful when you're building a long-running service that
    processes many clips and wants to skip the per-clip warm-up.

    $ python examples/03_reuse_loaded_model.py recording1.wav recording2.wav
    [warm] faster-whisper base.en ready in 1.84s
    [1/2] recording1.wav -> hello and welcome to the demo
    [2/2] recording2.wav -> what is the weather in paris
"""

from __future__ import annotations

import sys
from pathlib import Path

from voice_to_claude_code.transcribers import get_transcriber


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(
            "usage: python 03_reuse_loaded_model.py file1.wav [file2.wav ...]",
            file=sys.stderr,
        )
        return 2

    backend = get_transcriber("faster-whisper", model="base.en",
                              compute_type="int8")
    backend.warm_up()
    print(f"[ready] {backend!r}", file=sys.stderr)

    for i, arg in enumerate(argv[1:], start=1):
        wav = Path(arg)
        if not wav.exists():
            print(f"[skip] {wav} does not exist", file=sys.stderr)
            continue
        from voice_to_claude_code import transcribe_file  # local import
        text = transcribe_file(wav, model="base.en", language="en",
                               backend="faster-whisper")
        print(f"[{i}] {wav.name} -> {text.strip()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
