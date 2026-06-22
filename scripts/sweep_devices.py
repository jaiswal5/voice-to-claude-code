"""Sweep several input devices back-to-back and transcribe each.

Run:

    python sweep_devices.py

Defaults to devices [14, 11, 5, 18] (Bluetooth headset, Realtek front
panel, two more Realtek+bluetooth variants) at 3 seconds each. Tell
me which device to use; this script is a probe, not the dictation
flow itself.
"""

from __future__ import annotations

import sys
import time

import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel

DEFAULT_DEVICES = (14, 11, 5, 18)
DURATION_SEC = 3.0
SR = 16_000


def record_device(dev: int) -> tuple[np.ndarray | None, float, float]:
    try:
        audio = sd.rec(
            int(DURATION_SEC * SR),
            samplerate=SR,
            channels=1,
            dtype="float32",
            device=dev,
        )
        sd.wait()
    except Exception as e:  # noqa: BLE001
        print(f"  record err: {e}", file=sys.stderr)
        return None, 0.0, 0.0

    audio = audio.reshape(-1)
    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    rms = float(np.sqrt(np.mean(audio ** 2))) if audio.size else 0.0
    return audio, peak, rms


def main() -> int:
    devs = DEFAULT_DEVICES
    total = len(devs) * DURATION_SEC
    print(f"[sweep] probing devices {devs}, "
          f"recording {DURATION_SEC:.1f}s each "
          f"(~{total:.0f}s of speech required)",
          file=sys.stderr, flush=True)
    print("[cue] SPEAK NOW and keep talking — counting, repeating a "
          "phrase, or anything else with volume.",
          file=sys.stderr, flush=True)
    print()

    snippets = []
    for i, dev in enumerate(devs):
        print(f"[device {dev}]   record {DURATION_SEC:.1f}s "
              f"(slot {i + 1} of {len(devs)})...", flush=True)
        t0 = time.perf_counter()
        audio, peak, rms = record_device(dev)
        elapsed = time.perf_counter() - t0
        snippets.append((dev, audio, peak, rms))
        marker = "live" if peak > 1e-3 else "silent"
        print(f"           peak={peak:.4f} rms={rms:.4f} "
              f"[{marker}] wall={elapsed:.2f}s", flush=True)

    print()
    print("[sweep] all slots captured. transcribing...",
          file=sys.stderr, flush=True)
    print(f"[whisper] loading base.en...", file=sys.stderr, flush=True)
    t0 = time.perf_counter()
    model = WhisperModel("base.en", compute_type="int8")
    print(f"[whisper] ready in {time.perf_counter() - t0:.1f}s",
          file=sys.stderr, flush=True)

    for dev, audio, peak, rms in snippets:
        print()
        print(f"=== device {dev} ===")
        print(f"  peak={peak:.4f} rms={rms:.4f} "
              f"[{'live' if peak > 1e-3 else 'silent'}]")
        if audio is None or audio.size == 0 or peak < 1e-4:
            print("  (no audiable signal — nothing to transcribe)")
            continue
        try:
            segments, info = model.transcribe(audio, language="en")
            text = "".join(seg.text for seg in segments).strip()
        except Exception as e:  # noqa: BLE001
            print(f"  transcribe err: {e}")
            continue
        print(f"  lang={info.language!r} prob={info.language_probability:.2f}")
        print(f"  text: {text!r}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
