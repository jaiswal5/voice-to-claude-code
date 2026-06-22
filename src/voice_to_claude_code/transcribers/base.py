"""Transcriber base class + Transcript dataclass.

A transcriber takes a mono float32 audio buffer at 16 kHz and returns
a :class:`Transcript`. Implementations are free to:

* lazy-load their heavy dependency (torch, CTranslate2, mlx, …)
* cache the loaded model across calls in the same process
* surface backend-specific kwargs via ``__init__``

The Dispatcher in :mod:`voice_to_claude_code.transcribers.__init__`
caches a single instance per ``(backend, model, compute_type)``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Transcript:
    """Result of one transcription."""

    text: str
    #: Detected (or forced) language ISO code.
    language: str
    #: Backend's confidence in the language guess (0..1).
    language_probability: float
    #: Pipeline wall-clock seconds (decode time).
    duration_seconds: float


class Transcriber(ABC):
    """Pluggable Whisper backend.

    Implementations MUST be safe to construct BEFORE the heavy model
    is needed (a constructor that touches 200 MB of weights is OK but
    shouldn't bind the model at import time). For best startup
    latency, ship a :meth:`warm_up` that loads the model eagerly.
    """

    #: String identifier — matches ``--backend {name}`` from the CLI.
    name: str

    @abstractmethod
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
        """Decode ``audio`` (mono float32, expected at 16 kHz)."""

    def warm_up(self) -> None:
        """Load model weights now; cheap no-ops on subsequent calls.

        Default does nothing — backends that lazy-load benefit from
        overriding this to amortise cost across startup rather than
        incurring it on the first hotkey press.
        """


__all__ = ["Transcript", "Transcriber"]
