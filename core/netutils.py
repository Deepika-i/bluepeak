"""Small network helpers shared by the OTP and chatbot endpoints."""

from django.conf import settings


def client_ip(request):
    """Return the visitor's IP address.

    Behind Render's proxy, REMOTE_ADDR is the proxy's address - the same for
    every visitor - so per-IP rate limits would be shared by the whole site.
    Render passes the real address in X-Forwarded-For (first entry).
    The header is only trusted when USE_X_FORWARDED_FOR is on (automatic on
    Render, off on your own computer).
    """
    if getattr(settings, "USE_X_FORWARDED_FOR", False):
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    return request.META.get("REMOTE_ADDR", "unknown")
