import json
from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from core.netutils import client_ip

from .gemini import ask_gemini, GeminiError
from .knowledge import _company

MAX_MESSAGE_LEN = 500
MAX_HISTORY = 10
MAX_HISTORY_ITEM_LEN = 1500
MAX_BODY_BYTES = 20000
RATE_LIMITS = (("min", 10, 60), ("hour", 100, 3600))  # (name, max requests, seconds)

ERROR_STATUS = {
    "not_configured": 503,
    "timeout": 504,
    "network": 502,
    "quota": 503,
    "api": 502,
    "empty": 502,
}


def _fallback_message():
    phone = _company()["phone"]
    return (
        f"Sorry, I can't answer right now. Please try again shortly or contact us at {phone}.\n"
        f"மன்னிக்கவும், இப்போது பதிலளிக்க முடியவில்லை. சிறிது நேரம் கழித்து முயற்சிக்கவும் "
        f"அல்லது எங்களை அழைக்கவும்: {phone}."
    )


def _client_ip(request):
    # On Render the real visitor IP comes from X-Forwarded-For (see core/netutils.py).
    return client_ip(request)


def _rate_limited(ip):
    limited = False
    for name, limit, window in RATE_LIMITS:
        key = f"chatbot_rl:{name}:{ip}"
        if cache.add(key, 1, window):
            continue
        try:
            count = cache.incr(key)
        except ValueError:
            cache.set(key, 1, window)
            count = 1
        if count > limit:
            limited = True
    return limited


def _clean_history(raw):
    if not isinstance(raw, list):
        return []
    out = []
    for item in raw[-MAX_HISTORY:]:
        if not isinstance(item, dict):
            continue
        role, content = item.get("role"), item.get("content")
        if role in ("user", "assistant") and isinstance(content, str) and content.strip():
            out.append({"role": role, "content": content.strip()[:MAX_HISTORY_ITEM_LEN]})
    while out and out[0]["role"] != "user":  # Gemini expects the first turn to be the user's
        out.pop(0)
    return out


@require_POST
def chat_message(request):
    if len(request.body) > MAX_BODY_BYTES:
        return JsonResponse({"ok": False, "error": "Request too large."}, status=413)

    if _rate_limited(_client_ip(request)):
        return JsonResponse(
            {
                "ok": False,
                "error": "You are sending messages too quickly. Please wait a minute and try again.\n"
                         "நீங்கள் மிக வேகமாக செய்திகளை அனுப்புகிறீர்கள். ஒரு நிமிடம் காத்திருந்து மீண்டும் முயற்சிக்கவும்.",
            },
            status=429,
        )

    try:
        data = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Invalid request."}, status=400)
    if not isinstance(data, dict):
        return JsonResponse({"ok": False, "error": "Invalid request."}, status=400)

    message = data.get("message")
    if not isinstance(message, str) or not message.strip():
        return JsonResponse({"ok": False, "error": "Please type a message."}, status=400)
    message = message.strip()
    if len(message) > MAX_MESSAGE_LEN:
        return JsonResponse(
            {"ok": False, "error": f"Message is too long (max {MAX_MESSAGE_LEN} characters)."},
            status=400,
        )

    try:
        reply = ask_gemini(_clean_history(data.get("history")), message)
    except GeminiError as e:
        return JsonResponse(
            {"ok": False, "error": _fallback_message()},
            status=ERROR_STATUS.get(e.code, 502),
        )

    return JsonResponse({"ok": True, "reply": reply})