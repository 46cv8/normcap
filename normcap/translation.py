"""Local translation helpers."""

from __future__ import annotations

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


class TranslationError(RuntimeError):
    """Raised when translation fails or is unavailable."""


@dataclass(frozen=True)
class TranslationRequest:
    text: str
    source_language: str
    target_language: str


_translation_cache: dict[tuple[str, str], object] = {}


def translate_text(request: TranslationRequest) -> str:
    """Translate text using Argos Translate if available."""
    if not request.text.strip():
        return ""

    try:
        import argostranslate.translate as argos_translate
    except ModuleNotFoundError as exc:  # pragma: no cover - optional dependency
        raise TranslationError(
            "Argos Translate is not installed. Install it to enable translations."
        ) from exc

    languages = argos_translate.get_installed_languages()
    source_language = next(
        (lang for lang in languages if lang.code == request.source_language),
        None,
    )
    target_language = next(
        (lang for lang in languages if lang.code == request.target_language),
        None,
    )

    if not source_language or not target_language:
        raise TranslationError(
            "Missing Argos Translate language package for "
            f"{request.source_language} → {request.target_language}."
        )

    cache_key = (request.source_language, request.target_language)
    translation = _translation_cache.get(cache_key)
    if translation is None:
        translation = source_language.get_translation(target_language)
        if translation is None:
            raise TranslationError(
                f"No translation available for {cache_key[0]} → {cache_key[1]}."
            )
        _translation_cache[cache_key] = translation

    try:
        return translation.translate(request.text)
    except Exception as exc:  # pragma: no cover - safety net for external lib
        logger.exception("Translation failed.")
        raise TranslationError("Translation failed unexpectedly.") from exc
