"""Local translation helpers."""

from __future__ import annotations

import enum
import logging
import os
import urllib.error
import urllib.request
from dataclasses import dataclass

logger = logging.getLogger(__name__)

DEEPL_FREE_ENDPOINT = "https://api-free.deepl.com/v2/translate"
DEEPL_PRO_ENDPOINT = "https://api.deepl.com/v2/translate"
DEEPL_TIMEOUT_SECONDS = 15


class TranslationError(RuntimeError):
    """Raised when translation fails or is unavailable."""


class TranslationProvider(str, enum.Enum):
    LOCAL = "local"
    DEEPL = "deepl"


@dataclass(frozen=True)
class TranslationRequest:
    text: str
    source_language: str
    target_language: str


_translation_cache: dict[tuple[str, str], object] = {}


def translate_text(
    request: TranslationRequest,
    provider: TranslationProvider = TranslationProvider.LOCAL,
    deepl_api_key: str | None = None,
) -> str:
    """Translate text using the requested provider."""
    if not request.text.strip():
        return ""

    if provider == TranslationProvider.DEEPL:
        return _translate_deepl(request=request, api_key=deepl_api_key)

    return _translate_local(request=request)


def _translate_local(request: TranslationRequest) -> str:
    """Translate text using Argos Translate if available."""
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


def _translate_deepl(request: TranslationRequest, api_key: str | None) -> str:
    api_key = api_key or os.getenv("DEEPL_API_KEY", "")
    if not api_key:
        raise TranslationError(
            "DeepL API key missing. Set it in Settings → Translation or "
            "export DEEPL_API_KEY."
        )

    endpoint = DEEPL_PRO_ENDPOINT
    if api_key.endswith(":fx"):
        endpoint = DEEPL_FREE_ENDPOINT

    source_lang = _to_deepl_lang(request.source_language, allow_none=True)
    target_lang = _to_deepl_lang(request.target_language, allow_none=False)

    payload: dict[str, object] = {
        "text": [request.text],
        "target_lang": target_lang,
    }
    if source_lang:
        payload["source_lang"] = source_lang

    data = _json_dumps(payload).encode("utf-8")
    headers = {
        "Authorization": f"DeepL-Auth-Key {api_key}",
        "Content-Type": "application/json",
    }
    req = urllib.request.Request(endpoint, data=data, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=DEEPL_TIMEOUT_SECONDS) as response:
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise TranslationError(
            f"DeepL request failed ({exc.code}): {detail}"
        ) from exc
    except urllib.error.URLError as exc:
        raise TranslationError(f"DeepL connection error: {exc.reason}") from exc

    try:
        parsed = _json_loads(raw)
        translations = parsed.get("translations", [])
        if translations and isinstance(translations, list):
            text = translations[0].get("text")
            if isinstance(text, str):
                return text
    except Exception as exc:  # pragma: no cover - defensive
        raise TranslationError("DeepL response parsing failed.") from exc

    raise TranslationError("DeepL returned an unexpected response.")


def _to_deepl_lang(lang: str, allow_none: bool) -> str | None:
    mapping = {
        "en": "EN",
        "ja": "JA",
    }
    if not lang and allow_none:
        return None
    normalized = lang.lower()
    if normalized in mapping:
        return mapping[normalized]
    if allow_none:
        return None
    raise TranslationError(f"Unsupported DeepL language: {lang}")


def _json_dumps(payload: dict[str, object]) -> str:
    import json

    return json.dumps(payload)


def _json_loads(data: str) -> dict[str, object]:
    import json

    return json.loads(data)
