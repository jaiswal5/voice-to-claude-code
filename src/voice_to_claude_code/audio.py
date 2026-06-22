"""Audio helpers — device discovery, resampling, capture primitives.

The full recording flows live in :mod:`voice_to_claude_code.recorders`.
This module exposes:

* :func:`list_input_devices` — pretty-print ``sounddevice`` devices
* :func:`resample_mono` — fast polyphase resample for in-memory buffers
* :func:`record_blocking` — short N-second capture, used by all
  recorder implementations
"""

from __future__ import annotations

import sys
from typing import Any

import numpy as np

_DEFAULT_SAMPLE_RATE = 16_000
DEFAULT_SAMPLE_RATE = _DEFAULT_SAMPLE_RATE


def list_input_devices() -> int:
    """Print available input devices and exit (called from CLI)."""
    import sounddevice as sd  # noqa: PLC0415
    print("Available input devices:")
    for idx, dev in enumerate(sd.query_devices()):
        if dev["max_input_channels"] > 0:
            print(f"  [{idx}] {dev['name']} "
                  f"(inputs={dev['max_input_channels']}, "
                  f"default_sr={int(dev['default_samplerate'])} Hz)")
    return 0


# Internal alias so other modules in the package can access resampling
# without leaking the private name into the public API.
def _resample_mono(audio: np.ndarray, src_sr: int, dst_sr: int) -> np.ndarray:
    return resample_mono(audio, src_sr, dst_sr)


def resample_mono(audio: np.ndarray, src_sr: int, dst_sr: int) -> np.ndarray:
    """Polyphase resample a mono float32 buffer.

    Returns ``audio`` unchanged when ``src_sr == dst_sr`` — fast-path
    that avoids re-importing ``scipy`` for the common 16 kHz case.

    Falls back to linear interpolation when scipy is unavailable; that
    is good enough for dictation (no perceptual artifacts).
    """
    if src_sr == dst_sr or audio.size == 0:
        return audio
    try:
        from scipy.signal import resample_poly  # noqa: PLC0415
        from math import gcd  # noqa: PLC0415
        g = gcd(src_sr, dst_sr)
        return resample_poly(audio, dst_sr // g, src_sr // g).astype(
            np.float32, copy=False)
    except ImportError:
        # Linear interpolation fallback. Not broadcast-quality but it
        # preserves the speech envelope well enough for Whisper.
        ratio = dst_sr / src_sr
        n_out = int(round(audio.size * ratio))
        x_old = np.linspace(0.0, 1.0, audio.size, dtype=np.float32)
        x_new = np.linspace(0.0, 1.0, n_out,    dtype=np.float32)
        return np.interp(x_new, x_old, audio).astype(np.float32, copy=False)


def record_blocking(seconds: float, *, sample_rate: int = _DEFAULT_SAMPLE_RATE,
                    device: int | None = None) -> np.ndarray:
    """Capture ``seconds`` of mono float32 audio from ``device``.

    Used by ``recorders.fixed`` and as a fallback for the hotkey flow.
    Always recording BLOCKING — async work lives in the recorder modules.
    """
    import sounddevice as sd  # noqa: PLC0415
    print(f"[mic] recording {seconds:.1f}s — speak now...",
          file=sys.stderr, flush=True)
    sd.default.samplerate = sample_rate
    audio = sd.rec(
        int(seconds * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="float32",
        device=device,
    )
    sd.wait()
    return audio.reshape(-1)


def make_input_stream(callback: Any, *, sample_rate: int = _DEFAULT_SAMPLE_RATE,
                      device: int | None = None, blocksize: int = 1024):
    """Return a configured but NOT-YET-STARTED :class:`sd.InputStream`.

    Splitting construction from start lets ``recorders`` open the
    stream synchronously inside ``with`` blocks without the MME long-
    idle attenuation we hit in early prototypes.
    """
    import sounddevice as sd  # noqa: PLC0415
    sd.default.samplerate = sample_rate
    return sd.InputStream(
        samplerate=sample_rate,
        channels=1,
        dtype="float32",
        device=device,
        blocksize=blocksize,
        callback=callback,
    )


__all__ = [
    "DEFAULT_SAMPLE_RATE",
    "list_input_devices",
    "make_input_stream",
    "record_blocking",
    "resample_mono",
]
