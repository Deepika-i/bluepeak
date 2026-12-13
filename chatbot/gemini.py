import logging
import time

import requests
from django.conf import settings

from .knowledge import build_system_prompt

logger = logging.getLogger(__name__)

RETRY_STATUS = {500, 502, 503, 504}  # temporary problems on Google's side
TOTAL_BUDGET_SECONDS = 28  # the web page gives up after 35 s


class GeminiError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _models():
    """Main model first, then the backups (duplicates removed)."""
    names = [settings.GEMINI_MODEL]
    names += [m.strip() for m in settings.GEMINI_FALLBACK_MODELS.split(",")]
    seen, ordered = set(), []
    for name in names:
        if name and name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered


def _extract_text(response):
    try:
        parts = response.json()["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts).strip()
    except (ValueError, KeyError, IndexError, TypeError):
        return ""


def ask_gemini(history, message):
    """history: list of {"role": "user" | "assistant", "content": str}"""
    if not settings.GEMINI_API_KEY:
        logger.error(
            "Gemini: GEMINI_API_KEY is empty - on Render add it in the "
            "Environment tab (the .env file is not deployed)"
        )
        raise GeminiError("not_configured")

    contents = [
        {
            "role": "model" if h["role"] == "assistant" else "user",
            "parts": [{"text": h["content"]}],
        }
        for h in history
    ]
    contents.append({"role": "user", "parts": [{"text": message}]})

    payload = {
        "system_instruction": {"parts": [{"text": build_system_prompt()}]},
        "contents": contents,
        # Newer Gemini models reject sampling settings such as temperature/top_p/top_k
        # (HTTP 400), so only the output limit is sent.
        "generationConfig": {"maxOutputTokens": 2048},
    }
    headers = {
        "x-goog-api-key": settings.GEMINI_API_KEY,
        "Content-Type": "application/json",
    }

    deadline = time.monotonic() + TOTAL_BUDGET_SECONDS
    last_error = "api"

    for model in _models():
        url = f"{settings.GEMINI_API_BASE}/models/{model}:generateContent"

        for attempt in (1, 2):
            remaining = deadline - time.monotonic()
            if remaining < 3:
                raise GeminiError(last_error)

            try:
                r = requests.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=(5, min(15, remaining)),
                )
            except requests.Timeout:
                logger.warning("Gemini: model %s timed out", model)
                last_error = "timeout"
                break  # try the next model
            except requests.RequestException as exc:
                logger.error("Gemini: network error: %s", exc)
                raise GeminiError("network")

            if r.status_code == 200:
                text = _extract_text(r)
                if text:
                    return text
                logger.warning("Gemini: model %s gave no text: %s", model, r.text[:200])
                last_error = "empty"
                break

            if r.status_code in RETRY_STATUS:
                logger.warning(
                    "Gemini: model %s is busy/unavailable (HTTP %s), attempt %s",
                    model, r.status_code, attempt,
                )
                last_error = "api"
                if attempt == 1:
                    time.sleep(1)
                    continue  # one quick retry on the same model
                break  # then try the next model

            if r.status_code == 429:
                logger.warning("Gemini: model %s quota/rate limit reached", model)
                last_error = "quota"
                break

            # 400 / 401 / 403 / 404 ... : the terminal shows Google's real reason
            logger.error(
                "Gemini API error %s (model=%s): %s", r.status_code, model, r.text[:500]
            )
            last_error = "api"
            if r.status_code in (401, 403):
                raise GeminiError("api")  # a bad key will fail on every model
            break

    logger.error("Gemini: all models failed (last error: %s)", last_error)
    raise GeminiError(last_error)