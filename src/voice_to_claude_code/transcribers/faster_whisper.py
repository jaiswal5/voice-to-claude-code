"""faster-whisper backend — the default.

Backed by CTranslate2; supports CPU + CUDA + ROCm. Anti-hallucination
defaults lifted from upstream faster-whisper source.
"""

from __future__ import annotations

import time

import numpy as np

from ..models_registry import normalize_language
from .base import Transcript, Transcriber


class FasterWhisperTranscriber(Transcriber):
    """CTranslate2-backed Whisper — fast on CPU and CUDA."""

    name = "faster-whisper"

    def __init__(self, model: str, *, compute_type: str = "int8",
                 device: str = "auto"):
        self._model_name = model
        self._compute_type = compute_type
        self._device = device
        # Lazy: only constructed on first transcribe / warm_up call.
        self._model = None

    def _ensure_model(self):
        if self._model is not None:
            return
        from faster_whisper import WhisperModel  # noqa: PLC0415
        self._model = WhisperModel(
            self._model_name,
            compute_type=self._compute_type,
            device=self._device,
        )

    def warm_up(self) -> None:
        self._ensure_model()

    # ------------------------------------------------------------------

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
        resolved_lang = normalize_language(language)
        is_english_only = self._model_name.endswith(".en")

        kwargs: dict = {
            "vad_filter": True,
            "condition_on_previous_text": condition_on_previous_text,
            "no_repeat_ngram_size": no_repeat_ngram_size,
            "repetition_penalty": repetition_penalty,
        }
        if resolved_lang and not is_english_only:
            kwargs["language"] = resolved_lang
            kwargs["multilingual"] = True
        elif resolved_lang and is_english_only and resolved_lang != "en":
            print(
                f"[notice] model {self._model_name!r} is English-only; "
                f"language={resolved_lang!r} ignored.",
                # imported lazily to keep the import-time footprint tiny
                __import__("sys").stderr,
            )
        if initial_prompt:
            kwargs["initial_prompt"] = initial_prompt
        if hotwords:
            kwargs["hotwords"] = hotwords

        t0 = time.perf_counter()
        segments, info = self._model.transcribe(audio, **kwargs)
        text_parts: list[str] = []
        for seg in segments:
            text_parts.append(seg.text.strip())
            if verbose:
                print(f"[seg] {seg.start:6.2f}s → {seg.end:6.2f}s  "
                      f"{seg.text}", file=__import__("sys").stderr)
        text = " ".join(p for p in text_parts if p).strip()
        elapsed = time.perf_counter() - t0
        return Transcript(
            text=text,
            language=info.language,
            language_probability=float(info.language_probability),
            duration_seconds=elapsed,
        )


__all__ = ["FasterWhisperTranscriber"]
