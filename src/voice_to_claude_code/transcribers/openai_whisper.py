"""openai-whisper backend.

Reference PyTorch implementation. Slower than faster-whisper on CPU
but a useful cross-check. Install with:

    pip install voice-to-claude-code[openai]
"""

from __future__ import annotations

import time

import numpy as np

from ..models_registry import normalize_language
from .base import Transcript, Transcriber


class OpenAIWhisperTranscriber(Transcriber):
    """OpenAI's reference Whisper — the original PyTorch release."""

    name = "openai-whisper"

    def __init__(self, model: str, *, device: str | None = None):
        self._model_name = model
        self._device = device
        self._model = None

    def _ensure_model(self):
        if self._model is not None:
            return
        try:
            import whisper  # type: ignore[import-not-found]  # noqa: PLC0415
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                "openai-whisper backend requires the [openai] extra: "
                "`pip install voice-to-claude-code[openai]`. "
                f"Underlying import failed: {exc}"
            ) from exc
        self._model = whisper.load_model(self._model_name, device=self._device)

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
        self._ensure_model()
        resolved = normalize_language(language)
        # openai-whisper's source accepts an ndarray directly.
        t0 = time.perf_counter()
        result = self._model.transcribe(
            audio,
            language=resolved,
            initial_prompt=initial_prompt,
            verbose=verbose,
            condition_on_previous_text=condition_on_previous_text,
            no_repeat_ngram_size=no_repeat_ngram_size if no_repeat_ngram_size > 0 else None,
            repetition_penalty=repetition_penalty if repetition_penalty > 1.0 else None,
        )
        text = (result.get("text") or "").strip()
        elapsed = time.perf_counter() - t0
        # openai-whisper doesn't surface language probability; use 1.0
        # when language forced, 0.0 when None.
        return Transcript(
            text=text,
            language=resolved or result.get("language", "") or "",
            language_probability=1.0 if resolved else 0.0,
            duration_seconds=elapsed,
        )


__all__ = ["OpenAIWhisperTranscriber"]
