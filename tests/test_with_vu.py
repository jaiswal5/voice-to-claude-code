"""Realtime diagnostic: 3-second countdown, then record while printing a
live VU meter so you can see the audio levels streaming in.

Run:
    python test_with_vu.py --device 5 --duration 8
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np
import sounddevice as sd


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--device", type=int, required=True)
    p.add_argument("--duration", type=float, default=8.0)
    p.add_argument("--sr", type=int, default=16_000)
    args = p.parse_args()

    # Countdown so the user knows exactly when to start talking.
    print("[countdown] 3...", flush=True)
    time.sleep(1.0)
    print("[countdown] 2...", flush=True)
    time.sleep(1.0)
    print("[countdown] 1...", flush=True)
    time.sleep(1.0)
    print(f"[mic] LIVE — speak now for {args.duration:.1f}s. "
          f"VU meter prints peak amplitude per 100ms. "
          f"#s = level × 100. Empty line = silence.",
          flush=True)
    print("-" * 60, flush=True)

    chunk_sec = 0.1
    chunk_size = int(chunk_sec * args.sr)
    n_chunks = int(args.duration / chunk_sec)
    sd.default.samplerate = args.sr

    stream = sd.InputStream(
        samplerate=args.sr,
        channels=1,
        dtype="float32",
        device=args.device,
        blocksize=chunk_size,
    )
    stream.start()
    peaks = []
    try:
        for i in range(n_chunks):
            chunk, _ = stream.read(chunk_size)
            chunk = chunk.reshape(-1)
            peak = float(np.max(np.abs(chunk))) if chunk.size else 0.0
            peaks.append(peak)
            bar = "#" * int(peak * 100)
            sys.stdout.write(f"t+{i * chunk_sec:4.1f}s  peak={peak:.4f}  "
                             f"{bar}\n")
            sys.stdout.flush()
    finally:
        stream.stop()
        stream.close()

    audio = np.concatenate([
        np.zeros(0, dtype="float32")
    ])
    # Re-capture for the actual recorded buffer isn't necessary here —
    # the diagnostic prints are what matter. The script's job is to
    # confirm the user is hitting the mic, not to transcribe.

    arr = np.array(peaks)
    print("-" * 60)
    if arr.size:
        overall_peak = float(arr.max())
        overall_rms = float(np.sqrt((arr ** 2).mean()))
        voice_frames = int((arr > 0.05).sum())
        voice_pct = voice_frames / arr.size * 100
        print(f"frames        : {arr.size}")
        print(f"overall peak  : {overall_peak:.4f}")
        print(f"overall rms   : {overall_rms:.4f}")
        print(f"voice frames  : {voice_frames} ({voice_pct:.0f}%) "
              f"— frames with peak > 0.05 (typical voice)")
        if voice_pct < 5:
            print("[verdict] mic noise floor only — no speech detected.")
        elif voice_pct < 30:
            print("[verdict] some speech — but very sparse. "
                  "Try speaking louder / closer.")
        else:
            print("[verdict] good voice activity. "
                  "Run voice_to_code.py --device 5 to transcribe.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
