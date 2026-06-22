"""Curated Whisper model registry and per-language priming prompts.

The registry is informational — ``--model`` accepts any HuggingFace
repo id (or local path) that the active backend supports. The curated
list here exists for:

* the setup_ui menu (power users picking from checkboxes)
* ``voice-to-claude-code --list-models``
* the README "Which model?" comparison table

Per-language prompts are passed to Whisper as ``initial_prompt`` so
the decoder reaches for the right script from the very first frame.
The cost is one extra ~30 tokens of context per call.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class WhisperModelSpec:
    """Metadata for a single model variant offered by every backend."""

    #: Slug passed to ``--model`` (matches upstream release names).
    slug: str
    #: English-only model? (faster-whisper / openai-whisper both ship
    #: ``.en`` variants that refuse multilingual decoding).
    english_only: bool
    #: Approximate on-disk weight size, in MiB.
    size_mib: int
    #: One-line headline; "fastest", "balanced", "best accuracy".
    blurb: str
    #: Recommended use case (CPU / GPU / Apple Silicon / multilingual).
    recommended_for: str

    @property
    def multilingual(self) -> bool:
        return not self.english_only


#: Curated registry. Kept in release-order so the menu feels stable.
MODELS: tuple[WhisperModelSpec, ...] = (
    WhisperModelSpec("tiny.en",   True,   75,  "fastest, lowest accuracy",  "CPU / low-power dictation"),
    WhisperModelSpec("base.en",   True,   150, "balanced English",         "default for code dictation"),
    WhisperModelSpec("small.en",  True,   500, "more accurate English",    "quiet rooms, careful speech"),
    WhisperModelSpec("medium.en", True, 1500, "high-accuracy English",    "GPU + patient dictation"),
    WhisperModelSpec("tiny",      False,  75,  "fastest multilingual",    "low-power non-English"),
    WhisperModelSpec("base",      False, 150, "balanced multilingual",   "default multilingual"),
    WhisperModelSpec("small",     False, 500, "accurate multilingual",   "GPU + conversational non-English"),
    WhisperModelSpec("medium",    False,1500, "high-accuracy multilingual", "GPU + serious non-English"),
    WhisperModelSpec("large-v1",  False,1500, "Whisper large v1",         "research / high-accuracy"),
    WhisperModelSpec("large-v2",  False,1500, "Whisper large v2",         "research / high-accuracy"),
    WhisperModelSpec("large-v3",  False,3000, "Whisper large v3",         "state-of-the-art accuracy"),
    WhisperModelSpec("turbo",     False,1500, "distilled large-v3",       "near-v3 quality at 2× speed"),
)


#: CTranslate2 compute types. ``int8`` is the CPU sweet spot;
#: ``float16`` is the GPU sweet spot; ``float32`` is for bug-bashing.
COMPUTE_TYPES: tuple[str, ...] = ("int8", "int8_float16", "float16", "float32")


#: ISO 639-1 tags exposed by the CLI. Whisper supports ~99 languages;
#: this is a curated subset chosen so ``--list-languages`` fits on one
#: terminal screen and the curated UI menu is not overwhelming.
LANG_ALIASES: dict[str, str] = {
    "en": "english",  "ne": "nepali",   "hi": "hindi",     "mr": "marathi",
    "bh": "bhojpuri", "bn": "bengali",  "ur": "urdu",      "si": "sinhala",
    "ta": "tamil",    "te": "telugu",   "kn": "kannada",   "ml": "malayalam",
    "gu": "gujarati", "pa": "punjabi",  "or": "odia",      "as": "assamese",
    "zh": "chinese",  "ja": "japanese", "ko": "korean",    "es": "spanish",
    "pt": "portuguese", "fr": "french", "de": "german",    "ru": "russian",
    "ar": "arabic",   "tr": "turkish",  "vi": "vietnamese","th": "thai",
    "id": "indonesian", "ms": "malay",
}
NAME_TO_CODE: dict[str, str] = {n.lower(): c for c, n in LANG_ALIASES.items()}


#: Decoy prompts that bias Whisper toward the right script immediately
#: instead of letting it spend ~1 second guessing. Each is a single
#: sentence of the target language.
LANG_PROMPTS: dict[str, str] = {
    "ne": "यो वाक्य नेपाली भाषामा लेखिएको छ।",
    "hi": "यह वाक्य हिंदी भाषा में लिखा गया है।",
    "mr": "हे वाक्य मराठी भाषेत लिहिलेले आहे.",
    "zh": "这句话用中文写。",
    "ja": "この文章は日本語で書かれています。",
    "ko": "이 문장은 한국어로 작성되었습니다.",
    "ar": "هذه الجملة مكتوبة باللغة العربية.",
    "ru": "Это предложение написано на русском языке.",
    "es": "Esta frase está escrita en español.",
    "fr": "Cette phrase est écrite en français.",
    "de": "Dieser Satz ist auf Deutsch geschrieben.",
    "pt": "Esta frase está escrita em português.",
}


def normalize_language(value: str | None) -> str | None:
    """Map user-provided value → ISO 639-1 code, or ``None`` for auto."""
    if not value:
        return None
    v = value.strip().lower()
    if v in ("", "auto", "detect", "any", "*"):
        return None
    if v in LANG_ALIASES:
        return v  # already a 2-letter code
    if v in NAME_TO_CODE:
        return NAME_TO_CODE[v]
    return value  # let the backend surface "language not supported"


def find_model(slug: str) -> WhisperModelSpec | None:
    """Look up a curated entry; ``None`` for unknown slugs."""
    for m in MODELS:
        if m.slug == slug:
            return m
    return None


def list_supported_models() -> int:
    """Print a model summary table to stdout. Exits with code 0."""
    print("Supported Whisper model slugs (any HF repo id also accepted via --model):")
    print()
    slugs = [m.slug for m in MODELS]
    w = max(len(s) for s in slugs)
    for m in MODELS:
        marker = "EN" if m.english_only else "   "
        print(f"  {m.slug:<{w}}  [{marker}]  ~{m.size_mib:>4} MiB  "
              f"{m.blurb:<35}  ({m.recommended_for})")
    print()
    print("Examples:")
    print("  --model base.en         # English-only, fast (default)")
    print("  --model small.en        # English-only, more accurate")
    print("  --model large-v3        # multilingual, best quality")
    print("  --model Systran/faster-whisper-medium.en  # any HF repo")
    print()
    print(f"Last used model is cached at: {__cached_last_path()}")
    return 0


def __cached_last_path() -> str:
    # Avoid an import cycle with settings.
    from .settings import SETTINGS_PATH  # noqa: PLC0415
    return str(SETTINGS_PATH)


__all__ = [
    "COMPUTE_TYPES",
    "LANG_ALIASES",
    "LANG_PROMPTS",
    "MODELS",
    "NAME_TO_CODE",
    "WhisperModelSpec",
    "find_model",
    "list_supported_models",
    "normalize_language",
]


def list_languages() -> int:
    """Print the curated supported languages table. Exits with code 0."""
    print("Whisper-supported languages on this CLI (code or name both work):")
    print()
    rows = sorted(LANG_ALIASES.items(), key=lambda kv: kv[1])
    code_w = max(len(c) for c, _ in rows)
    for code, name in rows:
        print(f"  {code:<{code_w}}  {name}")
    print()
    print("Usage:")
    print("  --language auto                   # let Whisper auto-detect")
    print("  --language ne                     # force Nepali")
    print("  --language nepali                 # same as above")
    print("  --list-languages                  # this table")
    return 0
