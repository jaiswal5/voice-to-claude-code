"""Backend-agnostic transcriber registry + process-wide cache."""

from __future__ import annotations

import sys
from typing import Any

from .base import Transcript, Transcriber

#: Backend registry — populated lazily so optional backends are not
#: required at install time.
_REGISTRY: dict[str, type[Transcriber]] = {}

#: One instance per ``(backend, model, compute_type)`` for the lifetime
#: of the process. ``Any`` because the cached type depends on the backend.
_INSTANCES: dict[tuple[str, str, str], Transcriber] = {}


def register_backend(name: str):
    """Decorator used by concrete backends to register themselves."""
    def deco(cls: type[Transcriber]) -> type[Transcriber]:
        cls.name = name
        _REGISTRY[name] = cls
        return cls
    return deco


def available_backends() -> list[str]:
    """Backends whose heavy dependency imports successfully.

    Simply tries to import the backend's heavy module — does not
    download a model, does not allocate GPU memory. ``faster-whisper``
    is always available because it's a hard dependency.
    """
    out = ["faster-whisper"]

    def _try_import(modname: str) -> bool:
        try:
            __import__(modname)
            return True
        except Exception:
            return False

    if _try_import("whisper"):
        out.append("openai-whisper")
    if sys.platform == "darwin" and _try_import("mlx_whisper"):
        out.append("mlx-whisper")
    return out


def get_transcriber(backend: str, *, model: str,
                    compute_type: str = "int8",
                    device: str = "auto") -> Transcriber:
    """Return a cached transcriber instance for ``(backend, model)``.

    Raises :class:`KeyError` for unknown backends and :class:`RuntimeError`
    when an optional backend's dependency is not installed.
    """
    key = (backend, model, compute_type)
    if key in _INSTANCES:
        return _INSTANCES[key]
    if backend not in _REGISTRY:
        # Lazy-import so missing optional deps don't explode at startup.
        if backend == "openai-whisper":
            from .openai_whisper import OpenAIWhisperTranscriber  # noqa: PLC0415
            _REGISTRY["openai-whisper"] = OpenAIWhisperTranscriber
        elif backend == "mlx-whisper":
            from .mlx_whisper import MlxWhisperTranscriber  # noqa: PLC0415
            _REGISTRY["mlx-whisper"] = MlxWhisperTranscriber
        elif backend == "faster-whisper":
            from .faster_whisper import FasterWhisperTranscriber  # noqa: PLC0415
            _REGISTRY["faster-whisper"] = FasterWhisperTranscriber
        else:
            raise KeyError(
                f"unknown backend {backend!r}; choose from "
                f"{sorted(set(_REGISTRY) | {'faster-whisper','openai-whisper','mlx-whisper'})}"
            )

    cls = _REGISTRY[backend]
    if backend == "openai-whisper":
        instance = cls(model, device=device if device != "auto" else None)
    elif backend == "mlx-whisper":
        instance = cls(model)
    else:
        instance = cls(model, compute_type=compute_type, device=device)
    _INSTANCES[key] = instance
    return instance


# Auto-register the default backend on first import.
from .faster_whisper import (  # noqa: E402,F401
    FasterWhisperTranscriber,
)
_REGISTRY["faster-whisper"] = FasterWhisperTranscriber


__all__ = [
    "Transcript",
    "Transcriber",
    "available_backends",
    "get_transcriber",
    "register_backend",
]
