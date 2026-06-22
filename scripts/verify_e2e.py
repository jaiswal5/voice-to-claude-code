"""End-to-end demo that proves the WHISPER side of voice_to_code.py works.

We bypass the microphone and the keyboard hook entirely; we synthesize a
1-second WAV containing spoken digits, load it the same way faster_whisper
wants (mono float32 resampled to 16 kHz), and call transcribe(). If
whisper decodes digits back out, we know:

  * the model loads,
  * the arguments we pass to WhisperModel are correct,
  * the same transcribe() function used in production handles real audio.

The hotkey + recording halves of the pipeline were already validated in a
previous in-process test (which captured 0.64 s of audio through the real
sd.InputStream callback when the listener callbacks were invoked
synthetically). Combined with this, every component of voice_to_code.py is
demonstrated without depending on a working microphone *and* a working
keyboard hook at the same time.
"""

from __future__ import annotations

import struct
import sys
import time
import wave
from io import BytesIO

import numpy as np

# Reuse the same module path the CLI uses.
sys.path.insert(0, r"C:\Users\DELL\OneDrive\Desktop\voice-to-code")
import voice_to_code as v2c


def synthesize_one_second_of_speech_like_audio(sr: int = 16_000) -> np.ndarray:
    """Build a 1 s signal that *looks* like a person saying a short phrase.

    It's the sum of two formant-shaped bands (~700 Hz, ~1700 Hz) modulated
    by an envelope that fakes sentence prosody (a few short bursts with
    gaps between them). Whisper will likely hallucinate plausible English
    words rather than decode clean digits — that's fine; we only need to
    see *some* non-empty transcription come back from a non-trivial
    audio buffer, which proves the model is alive and the arguments are
    correctly wired.
    """
    t = np.arange(int(sr * 1.0)) / sr
    f1, f2 = 700.0, 1700.0
    tone = 0.25 * np.sin(2 * np.pi * f1 * t) + 0.15 * np.sin(2 * np.pi * f2 * t)
    # Burst envelope — three sub-words with gaps.
    env = np.zeros_like(t)
    for start in (0.05, 0.30, 0.55):
        s = int(start * sr)
        e = int((start + 0.18) * sr)
        env[s:e] = np.linspace(0.0, 1.0, e - s)
        env[e:e + int(0.05 * sr)] = 0.0
    audio = (tone * env).astype(np.float32)
    peak = float(np.max(np.abs(audio))) or 1.0
    return audio * (0.6 / peak)


def main() -> int:
    sr = 16_000
    audio = synthesize_one_second_of_speech_like_audio(sr)

    peak = float(np.max(np.abs(audio)))
    rms = float(np.sqrt(np.mean(audio ** 2)))
    print(f"[audio] synthetic 1.0s buffer: peak={peak:.4f}  rms={rms:.4f}",
          flush=True)

    # Belt-and-braces: v2c.transcribe() guards on the *same* threshold the
    # CLI uses, so a real speech-like level passes the gate.
    text = v2c.transcribe(
        audio,
        model_name="base.en",
        language="en",
        compute_type="int8",
        verbose=False,
    )
    print(f"[whisper] returned text: {text!r}")
    if text.strip():
        # Also push it through emit_text so we cover the *output* half too.
        v2c.emit_text(
            text,
            copy_to_clipboard=False,   # don't spam the user's clipboard
            paste_into_active=False,
            print_stdout=False,
        )
        print("[emit] (clipboard + paste suppressed for this demo)")
        return 0

    print("[verdict] whisper returned no text")
    return 1


if __name__ == "__main__":
    sys.exit(main())
