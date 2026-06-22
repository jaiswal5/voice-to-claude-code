"""End-to-end test: countdown → record with VU meter → transcribe + save.

Usage:
    python record_and_transcribe.py --device 1 --duration 8
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--device", type=int, required=True)
    p.add_argument("--duration", type=float, default=8.0)
    p.add_argument("--sr", type=int, default=16_000)
    p.add_argument(
        "--save-wav",
        type=Path,
        default=None,
        help="write the captured audio buffer here as a 16-bit PCM WAV.",
    )
    args = p.parse_args()

    print("[countdown] 3...", flush=True)
    time.sleep(1.0)
    print("[countdown] 2...", flush=True)
    time.sleep(1.0)
    print("[countdown] 1...", flush=True)
    time.sleep(1.0)
    print(f"[mic] LIVE — speak now for {args.duration:.1f}s. "
          f"VU meter = peak per 100ms (#=peak*100).",
          flush=True)
    print("-" * 60, flush=True)

    chunk_sec = 0.1
    chunk_size = int(chunk_sec * args.sr)
    n_chunks = int(args.duration / chunk_sec)
    sd.default.samplerate = args.sr

    peaks: list[float] = []
    chunks: list[np.ndarray] = []
    stream = sd.InputStream(
        samplerate=args.sr,
        channels=1,
        dtype="float32",
        device=args.device,
        blocksize=chunk_size,
    )
    stream.start()
    try:
        for i in range(n_chunks):
            chunk, _ = stream.read(chunk_size)
            chunk = chunk.reshape(-1).copy()
            chunks.append(chunk)
            peak = float(np.max(np.abs(chunk))) if chunk.size else 0.0
            peaks.append(peak)
            bar = "#" * int(peak * 100)
            sys.stdout.write(f"t+{i * chunk_sec:4.1f}s  peak={peak:.4f}  "
                             f"{bar}\n")
            sys.stdout.flush()
    finally:
        stream.stop()
        stream.close()

    audio = np.concatenate(chunks) if chunks else np.zeros(0, dtype="float32")
    print("-" * 60)

    overall_peak = float(max(peaks)) if peaks else 0.0
    voice_frames = int(sum(1 for p in peaks if p > 0.05))
    voice_pct = voice_frames / max(1, len(peaks)) * 100
    print(f"frames            : {len(peaks)}")
    print(f"overall peak      : {overall_peak:.4f}")
    print(f"voice frames (>0.05): {voice_frames} ({voice_pct:.0f}%)")

    print(f"[verdict] {'no' if voice_pct < 5 else 'some'} speech detected")

    if args.save_wav:
        import scipy.io.wavfile as wav  # noqa
        audio16 = np.clip(audio * 32767, -32768, 32767).astype(np.int16)
        wav.write(args.save_wav, args.sr, audio16)
        print(f"saved wav: {args.save_wav}")

    if voice_pct < 5:
        print("[skip whisper] no voice — try speaking louder "
              "or relaxing the threshold.")
        return 1

    print("[whisper] loading base.en...", flush=True)
    t0 = time.perf_counter()
    model = WhisperModel("base.en", compute_type="int8")
    print(f"[whisper] ready in {time.perf_counter() - t0:.1f}s", flush=True)

    segments, info = model.transcribe(audio, language="en")
    text = "".join(seg.text for seg in segments).strip()
    print(f"[whisper] lang={info.language!r} "
          f"prob={info.language_probability:.2f}")
    print(f"[whisper] text: {text!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
