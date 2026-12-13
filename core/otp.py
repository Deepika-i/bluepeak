"""One-time-password (OTP) verification by email OR phone.

The customer chooses one channel. The code is never stored in plain text:
only an HMAC of it is kept in the visitor's Django session, together with the
expiry time and the number of wrong attempts.
"""

import hashlib
import hmac
import logging
import re
import secrets
import time
from datetime import timedelta

import requests

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.utils import timezone

from .netutils import client_ip


logger = logging.getLogger(__name__)

SESSION_KEY = "bp_otp"
CHANNELS = ("phone", "email")
PHONE_RE = re.compile(r"^[6-9]\d{9}$")


class OTPError(Exception):
    def __init__(self, message, status=400, retry_after=0):
        super().__init__(message)
        self.message = message
        self.status = status
        self.retry_after = retry_after


# ---------- Normalising / masking ----------

def normalize_phone(raw):
    digits = re.sub(r"[\s\-]", "", raw or "")

    if digits.startswith("+91"):
        digits = digits[3:]

    return digits if PHONE_RE.match(digits) else None


def normalize_email(raw):
    value = (raw or "").strip().lower()

    if not value or len(value) > 254:
        return None

    try:
        validate_email(value)
    except ValidationError:
        return None

    return value


def normalize(channel, raw):
    if channel == "phone":
        return normalize_phone(raw)

    if channel == "email":
        return normalize_email(raw)

    return None


def mask(channel, target):
    if channel == "phone":
        return "+91-******" + target[-4:]

    name, _, domain = target.partition("@")

    return name[:1] + "***@" + domain


# ---------- Internals ----------

def _digest(code, channel, target):
    msg = f"{channel}:{target}:{code}".encode()

    return hmac.new(
        settings.SECRET_KEY.encode(),
        msg,
        hashlib.sha256
    ).hexdigest()


def _hit(key, limit, window):
    """Count one event; return True when limit has been exceeded."""

    if cache.add(key, 1, window):
        return False

    try:
        return cache.incr(key) > limit

    except ValueError:
        cache.set(key, 1, window)
        return False


def _echo_allowed(channel):
    """Allow OTP display only during local development."""

    if not (settings.DEBUG and settings.OTP_DEV_ECHO):
        return False

    if channel == "email":
        return any(
            backend in settings.EMAIL_BACKEND
            for backend in ("console", "locmem")
        )

    return settings.SMS_BACKEND == "console"


def _sms_can_deliver():
    """True only when a phone OTP can really reach (or be shown to) the user.

    The "console" SMS backend just prints the code in the server log. On a
    live site nobody sees that, so we must not tell the visitor "OTP sent".
    """
    backend = settings.SMS_BACKEND

    if backend == "twilio":
        return bool(
            settings.TWILIO_ACCOUNT_SID
            and settings.TWILIO_AUTH_TOKEN
            and settings.TWILIO_FROM_NUMBER
        )

    if backend == "console":
        return _echo_allowed("phone")

    return False


# ---------- Email delivery ----------

def _send_email_emailjs(to, code):
    """Send through EmailJS's REST API (called from the server, never the browser)."""
    response = requests.post(
        "https://api.emailjs.com/api/v1.0/email/send",
        json={
            "service_id": settings.EMAILJS_SERVICE_ID,
            "template_id": settings.EMAILJS_TEMPLATE_ID,
            "user_id": settings.EMAILJS_PUBLIC_KEY,
            "accessToken": settings.EMAILJS_PRIVATE_KEY,
            "template_params": {
                # names used by the EmailJS "One-Time Password" template
                "email": to,
                "passcode": code,
                "time": timezone.localtime(
                    timezone.now()
                    + timedelta(seconds=settings.OTP_TTL_SECONDS)
                ).strftime("%I:%M %p"),
                # extra names, in case you edit the template
                "to_email": to,
                "otp_code": code,
                "minutes": settings.OTP_TTL_SECONDS // 60,
                "company": "BluePeak Infra & Constructions",
            },
        },
        timeout=10,
    )

    if response.status_code >= 400:
        logger.error(
            "EmailJS failed %s: %s", response.status_code, response.text[:300]
        )
        raise RuntimeError("EmailJS error")


def _send_email(to, code):
    minutes = settings.OTP_TTL_SECONDS // 60

    if settings.EMAILJS_ENABLED:
        _send_email_emailjs(to, code)
        return

    if "resend" in settings.EMAIL_BACKEND:  # only when EmailJS is not used

        if not settings.RESEND_API_KEY:
            raise ImproperlyConfigured(
                "RESEND_API_KEY is empty - add it in the Render Environment tab"
            )

        if settings.DEFAULT_FROM_EMAIL.lower().endswith("@resend.dev"):
            # Resend only lets this test sender deliver to your own Resend
            # login email. Every other visitor gets a 403 until a domain is
            # verified in Resend.
            logger.warning(
                "DEFAULT_FROM_EMAIL is %s: Resend delivers it ONLY to the "
                "email address of your Resend account. Verify a domain in "
                "Resend and set DEFAULT_FROM_EMAIL to an address on it.",
                settings.DEFAULT_FROM_EMAIL,
            )

    send_mail(
        subject="Your BluePeak verification code",

        message=(
            f"Your BluePeak Infra & Constructions verification code is {code}.\n"
            f"It is valid for {minutes} minutes. Do not share it with anyone.\n\n"
            "If you did not request this, you can ignore this email."
        ),

        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[to],
        fail_silently=False,
    )


# ---------- SMS delivery ----------

def _send_sms(phone, code):
    minutes = settings.OTP_TTL_SECONDS // 60

    body = (
        f"{code} is your BluePeak verification code. "
        f"Valid for {minutes} minutes. Do not share it."
    )

    backend = settings.SMS_BACKEND

    if backend == "console":
        print(
            f"\n[SMS to +91{phone}] {body}\n",
            flush=True
        )
        return

    if backend == "twilio":

        sid = settings.TWILIO_ACCOUNT_SID
        token = settings.TWILIO_AUTH_TOKEN
        sender = settings.TWILIO_FROM_NUMBER

        if not (sid and token and sender):
            raise ImproperlyConfigured(
                "Twilio settings are missing in .env"
            )

        response = requests.post(
            f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",

            data={
                "To": "+91" + phone,
                "From": sender,
                "Body": body,
            },

            auth=(sid, token),
            timeout=10,
        )

        if response.status_code >= 400:
            logger.error(
                "Twilio SMS failed %s: %s",
                response.status_code,
                response.text[:200]
            )

            raise RuntimeError("SMS provider error")

        return

    raise ImproperlyConfigured(
        f"Unknown SMS_BACKEND '{backend}'"
    )


# ---------- Public API ----------

def send_otp(request, channel, raw_target):

    target = normalize(channel, raw_target)

    if not target:
        raise OTPError(
            "Enter a valid 10-digit Indian mobile number."
            if channel == "phone"
            else "Enter a valid email address."
        )

    if channel == "phone" and not _sms_can_deliver():
        logger.error(
            "Phone OTP requested but SMS_BACKEND=%r cannot deliver messages. "
            "Set SMS_BACKEND=twilio with the TWILIO_* values, or use email.",
            settings.SMS_BACKEND,
        )

        raise OTPError(
            "SMS verification isn't available right now. "
            "Please choose Email to verify.",
            503
        )

    now = time.time()

    state = request.session.get(SESSION_KEY) or {}

    if (
        state.get("channel") == channel
        and state.get("target") == target
    ):

        wait = int(
            settings.OTP_RESEND_SECONDS
            - (now - state.get("sent_at", 0))
        )

        if wait > 0:
            raise OTPError(
                f"Please wait {wait}s before requesting another OTP.",
                429,
                wait
            )

    ip = client_ip(request)

    target_key = hashlib.sha1(
        f"{channel}:{target}".encode()
    ).hexdigest()

    if (
        _hit(
            f"otp_t:{target_key}",
            settings.OTP_MAX_SENDS_PER_TARGET,
            3600
        )
        or
        _hit(
            f"otp_ip:{ip}",
            settings.OTP_MAX_SENDS_PER_IP,
            3600
        )
    ):

        raise OTPError(
            "Too many OTP requests. Please try again after some time.",
            429,
            3600
        )

    code = f"{secrets.randbelow(10 ** 6):06d}"

    try:

        if channel == "email":
            _send_email(target, code)

        else:
            _send_sms(target, code)

    except Exception:

        logger.exception(
            "OTP delivery failed (%s)",
            channel
        )

        raise OTPError(
            "We couldn't send the OTP right now. Please try the other option "
            "or contact us directly.",
            502
        )

    request.session[SESSION_KEY] = {
        "channel": channel,
        "target": target,
        "hash": _digest(code, channel, target),
        "sent_at": now,
        "expires": now + settings.OTP_TTL_SECONDS,
        "attempts": 0,
        "verified": False,
    }

    request.session.modified = True

    return {
        "masked": mask(channel, target),
        "cooldown": settings.OTP_RESEND_SECONDS,
        "dev_otp": code if _echo_allowed(channel) else None,
    }


# ---------- OTP verification ----------

def verify_otp(request, raw_code):

    state = request.session.get(SESSION_KEY)

    if not state:
        raise OTPError("Please request an OTP first.")

    if state.get("verified"):
        return state["channel"]

    code = re.sub(r"\s", "", raw_code or "")

    if not re.fullmatch(r"\d{6}", code):
        raise OTPError("Enter the 6-digit OTP.")

    if time.time() > state["expires"]:

        request.session.pop(SESSION_KEY, None)

        raise OTPError(
            "This OTP has expired. Please request a new one."
        )

    if state["attempts"] >= settings.OTP_MAX_ATTEMPTS:

        request.session.pop(SESSION_KEY, None)

        raise OTPError(
            "Too many wrong attempts. Please request a new OTP.",
            429
        )

    expected = _digest(
        code,
        state["channel"],
        state["target"]
    )

    if not hmac.compare_digest(expected, state["hash"]):

        state["attempts"] += 1

        request.session[SESSION_KEY] = state

        left = (
            settings.OTP_MAX_ATTEMPTS
            - state["attempts"]
        )

        if left <= 0:

            request.session.pop(SESSION_KEY, None)

            raise OTPError(
                "Too many wrong attempts. Please request a new OTP.",
                429
            )

        raise OTPError(
            f"Incorrect OTP. {left} attempt(s) left."
        )

    state["verified"] = True
    state["verified_at"] = time.time()

    request.session[SESSION_KEY] = state

    return state["channel"]


# ---------- Verification status ----------

def is_verified(request, channel, target):

    state = request.session.get(SESSION_KEY) or {}

    return bool(
        state.get("verified")
        and state.get("channel") == channel
        and state.get("target") == target
        and time.time() - state.get("verified_at", 0)
        <= settings.OTP_VERIFIED_SECONDS
    )


# ---------- Consume verification ----------

def consume(request):
    """A verification can be used for one submission only."""

    request.session.pop(SESSION_KEY, None)