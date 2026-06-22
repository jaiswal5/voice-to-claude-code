"""Batch-transcribe every WAV in a folder.

Useful for turning a pile of voice-memo recordings into a searchable
text corpus, or transcribing a podcast's intro/outro WAVs.

    $ python examples/02_batch_transcribe_folder.py ./memos/ ./out.txt
    [1/12] 001.wav
    [2/12] 002.wav
    ...
    wrote 12 transcripts to ./out.txt

The same backend is invoked once per file. faster-whisper caches the
loaded model in process memory, so subsequent files avoid the model
warm-up cost.
"""

from __future__ import annotations

import sys
from pathlib import Path

from voice_to_claude_code import transcribe_file


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print(
            "usage: python 02_batch_transcribe_folder.py <input_dir> <output_file>",
            file=sys.stderr,
        )
        return 2
    in_dir = Path(argv[1])
    out_path = Path(argv[2])
    if not in_dir.is_dir():
        print(f"[err] {in_dir} is not a directory", file=sys.stderr)
        return 2

    wavs = sorted(in_dir.glob("*.wav"))
    if not wavs:
        print(f"[err] no .wav files in {in_dir}", file=sys.stderr)
        return 2

    out_path.parent.mkdir(parents=True, exist_ok=True)
    transcribed = 0
    with out_path.open("w", encoding="utf-8") as fh:
        for i, wav in enumerate(wavs, start=1):
            print(f"[{i}/{len(wavs)}] {wav.name}", file=sys.stderr)
            text = transcribe_file(wav, model="base.en", language="en")
            fh.write(f"\n## {wav.stem}\n\n{text.strip()}\n")
            transcribed += 1

    print(f"wrote {transcribed} transcripts to {out_path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
