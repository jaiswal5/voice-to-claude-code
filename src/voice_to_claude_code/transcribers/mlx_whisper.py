"""mlx-whisper backend for Apple Silicon.

Uses Apple's MLX framework for native Metal acceleration on M-series
chips. Install with:

    pip install voice-to-claude-code[mlx]
"""

from __future__ import annotations

import time

import numpy as np

from ..models_registry import normalize_language
from .base import Transcript, Transcriber


class MlxWhisperTranscriber(Transcriber):
    """Native Metal-accelerated Whisper for Apple Silicon (M1/M2/M3)."""

    name = "mlx-whisper"

    def __init__(self, model: str):
        self._model_name = model

    def transcribe(
        self,
        audio: np.ndarray,
        *,
        language: str | None = None,
        initial_prompt: str | None = None,
        hotwords: str | None = None,
        verbose: bool = False,
        condition_on_previous_text: bool = False,
        no_repeat_ngram_size: int = 3,
        repetition_penalty: float = 1.05,
    ) -> Transcript:
        if audio.size == 0:
            return Transcript("", language or "", 0.0, 0.0)
        try:
            import mlx_whisper  # type: ignore[import-not-found]  # noqa: PLC0415
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                "mlx-whisper backend requires the [mlx] extra and an "
                "Apple-Silicon Mac: `pip install voice-to-claude-code[mlx]`. "
                f"Underlying import failed: {exc}"
            ) from exc

        resolved = normalize_language(language)
        kw: dict = {"path_or_hf_repo": self._model_name, "verbose": verbose}
        if resolved:
            kw["language"] = resolved
        if initial_prompt:
            kw["initial_prompt"] = initial_prompt
        # mlx-whisper doesn't expose repetition_penalty / no_repeat_ngram_size
        # directly; ``condition_on_previous_text`` is a top-level kwarg.
        kw["condition_on_previous_text"] = condition_on_previous_text

        t0 = time.perf_counter()
        result = mlx_whisper.transcribe(audio, **kw) or {}
        elapsed = time.perf_counter() - t0
        # mlx-whisper returns {"text": ..., "language": ..., "segments": [...]}.
        text = (result.get("text") or "").strip()
        lang = result.get("language", "") or resolved or ""
        return Transcript(
            text=text,
            language=lang,
            language_probability=1.0 if resolved else 0.0,
            duration_seconds=elapsed,
        )


__all__ = ["MlxWhisperTranscriber"]
