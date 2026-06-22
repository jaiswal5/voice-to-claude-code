"""Tests for the curated Whisper model registry.

The registry is the single source of truth for `--model` flag choices
plus their disk-size and language hints. These tests catch
regressions when a slug gets renamed or a tuple goes missing.
"""

from __future__ import annotations

import pytest

from voice_to_claude_code.models_registry import (
    COMPUTE_TYPES,
    MODELS,
    NAME_TO_CODE,
    WhisperModelSpec,
    find_model,
    list_languages,
    list_supported_models,
    normalize_language,
)


def test_registry_is_nonempty() -> None:
    assert len(MODELS) >= 5, "registry should ship at least 5 curated models"


def test_known_slugs_are_present() -> None:
    """Every model listed in the README must be in the registry."""
    slugs = {m.slug for m in MODELS}
    for required in ("tiny.en", "base.en", "small.en", "medium.en",
                     "large-v3", "turbo"):
        assert required in slugs, f"{required!r} missing from MODELS"


def test_default_model_alias_resolves() -> None:
    """``base.en`` (the CLI default) must resolve to a registry entry."""
    model = find_model("base.en")
    assert model is not None
    assert model.slug == "base.en"
    assert model.size_mib > 0
    assert model.english_only


def test_english_only_flag_is_correct() -> None:
    """``.en`` suffix means English-only."""
    en_models = [m.slug for m in MODELS if m.english_only]
    for slug in en_models:
        assert slug.endswith(".en"), slug


def test_model_spec_is_frozen() -> None:
    """Dataclass is frozen: assignments raise. Tests we don't mutate."""
    model = find_model("base.en")
    assert model is not None
    with pytest.raises((AttributeError, Exception)):
        model.slug = "tampered"  # type: ignore[misc]


def test_model_spec_multilingual_property() -> None:
    """``multilingual`` is the inverse of ``english_only``."""
    en = find_model("base.en")
    multi = find_model("base")
    assert en is not None and en.multilingual is False
    assert multi is not None and multi.multilingual is True


def test_list_supported_models_returns_zero() -> None:
    """``--list-models`` should just print without raising."""
    rc = list_supported_models()
    assert rc == 0


def test_list_languages_returns_zero() -> None:
    """``--list-languages`` should just print without raising."""
    rc = list_languages()
    assert rc == 0


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("en", "en"),
        ("EN", "en"),
        ("english", "en"),
        ("ne", "ne"),
        ("nepali", "ne"),
        ("hindi", "hi"),
        ("hi", "hi"),
    ],
)
def test_normalize_language_aliases(raw: str, expected: str) -> None:
    assert normalize_language(raw) == expected


@pytest.mark.parametrize("raw", ["", "auto", "AUTO", "detect", "any", "*"])
def test_normalize_language_auto_returns_none(raw: str) -> None:
    assert normalize_language(raw) is None


def test_normalize_language_passes_through_unsupported() -> None:
    """Unknown codes fall through (the backend surfaces the error)."""
    assert normalize_language("klingon") == "klingon"


def test_unknown_model_is_none() -> None:
    """find_model() returns None for slugs the registry doesn't know."""
    assert find_model("not-a-real-model-42") is None


def test_compute_types_have_int8_first() -> None:
    """``int8`` is the CPU sweet spot and must lead the choices list."""
    assert COMPUTE_TYPES[0] == "int8"
    assert "float16" in COMPUTE_TYPES
    assert "float32" in COMPUTE_TYPES


def test_name_to_code_inverted() -> None:
    """NAME_TO_CODE is the inverse of LANG_ALIASES by English name."""
    assert NAME_TO_CODE["english"] == "en"
    assert NAME_TO_CODE["nepali"] == "ne"
    assert NAME_TO_CODE["hindi"] == "hi"


def test_whisper_model_spec_dataclass_attributes() -> None:
    """Sanity check every documented attribute is on the class."""
    model = find_model("tiny.en")
    assert model is not None
    assert isinstance(model, WhisperModelSpec)
    for attr in ("slug", "english_only", "size_mib", "blurb",
                 "recommended_for", "multilingual"):
        assert hasattr(model, attr), attr
