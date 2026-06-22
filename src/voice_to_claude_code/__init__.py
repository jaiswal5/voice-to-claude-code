"""voice-to-claude-code — hands-free voice dictation for terminal workflows.

Public API:

    >>> from voice_to_claude_code import transcribe_file
    >>> text = transcribe_file("recording.wav")

A typical end user never imports this package directly — they install
the ``vtc`` console script and use it from any terminal:

    vtc --hotkey f5 --out notes.md

Three transcription backends are supported out of the box:

* ``faster-whisper``  — CTranslate2-based, the default (CPU + GPU, fast, int8)
* ``openai-whisper``  — reference PyTorch implementation (`pip install voice-to-claude-code[openai]`)
* ``mlx-whisper``     — Apple-Silicon native (`pip install voice-to-claude-code[mlx]`)

Any HuggingFace model id (or local path) accepted by the active backend
can be passed via ``--model``.
"""

from __future__ import annotations

__version__ = "2.0.0"
__all__ = [
    "__version__",
    "transcribe_file",
    "transcribe_array",
    "load_settings",
    "save_settings",
    "list_input_devices",
    "list_supported_models",
    "add_status_listener",
]

import numpy as np

from .audio import list_input_devices
from .models_registry import list_supported_models
from .settings import load_settings, save_settings
from .status import add_status_listener


def transcribe_file(path: str | "os.PathLike[str]", *, model: str = "base.en",
                    language: str | None = "en", backend: str = "faster-whisper",
                    compute_type: str = "int8",
                    initial_prompt: str | None = None,
                    hotwords: str | None = None) -> str:
    """Transcribe a WAV file from disk.

    Convenience wrapper around :func:`transcribe_array` that reads the
    audio with ``soundfile`` (already a faster-whisper transitive dep).
    Returns the joined transcript string.

    Parameters
    ----------
    path:
        Path to a mono 16 kHz (or resampled) WAV file.
    model:
        Whisper model slug or HuggingFace repo id.
    language:
        ISO 639-1 code (``en``, ``ne``, ...) or English name; ``None``
        = auto-detect.
    backend:
        One of ``"faster-whisper"``, ``"openai-whisper"``, ``"mlx-whisper"``.
    compute_type:
        CTranslate2 compute type for ``faster-whisper`` only.
    """
    import soundfile as sf  # noqa: PLC0415
    audio, _sr = sf.read(str(path), dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    return transcribe_array(
        audio, sample_rate=_sr, model=model, language=language,
        backend=backend, compute_type=compute_type,
        initial_prompt=initial_prompt, hotwords=hotwords,
    )


def transcribe_array(audio: np.ndarray, *, sample_rate: int = 16_000,
                     model: str = "base.en",
                     language: str | None = "en",
                     backend: str = "faster-whisper",
                     compute_type: str = "int8",
                     initial_prompt: str | None = None,
                     hotwords: str | None = None) -> str:
    """Transcribe an in-memory float32 mono audio buffer.

    Resamples to 16 kHz if needed. Caches the loaded model so repeated
    calls in one process are cheap.
    """
    from .transcribers import get_transcriber  # noqa: PLC0415
    from .audio import _resample_mono  # noqa: PLC0415

    if audio.dtype != np.float32:
        audio = audio.astype(np.float32, copy=False)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if sample_rate != 16_000:
        audio = _resample_mono(audio, sample_rate, 16_000)

    tr = get_transcriber(backend, model=model, compute_type=compute_type)
    return tr.transcribe(
        audio,
        language=language,
        initial_prompt=initial_prompt,
        hotwords=hotwords,
    ).text
