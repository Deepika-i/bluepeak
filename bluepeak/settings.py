"""Django settings for the BluePeak Infra & Constructions website.

Works locally (SQLite, console email/SMS) and on Render (PostgreSQL, WhiteNoise).
"""

import os
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def _env_bool(name, default):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _env_list(name, default=""):
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------
SECRET_KEY = os.getenv(
    "DJANGO_SECRET_KEY", "django-insecure-bluepeak-dev-key-change-me-in-production"
)
DEBUG = _env_bool("DEBUG", True)  # set DEBUG=False on Render

# Hosts: from ALLOWED_HOSTS env + Render's own hostname (added automatically).
ALLOWED_HOSTS = _env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
RENDER_EXTERNAL_HOSTNAME = os.getenv("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
if DEBUG and not ALLOWED_HOSTS:
    ALLOWED_HOSTS = ["*"]

# Needed for forms / OTP requests over https on Render.
CSRF_TRUSTED_ORIGINS = _env_list("CSRF_TRUSTED_ORIGINS", "https://*.onrender.com")

# Render sits behind a proxy that terminates SSL.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",
    "chatbot",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # must be right after SecurityMiddleware
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "bluepeak.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.site_data",
            ],
        },
    },
]

WSGI_APPLICATION = "bluepeak.wsgi.application"

# ---------------------------------------------------------------------------
# Database
# Uses DATABASE_URL (Render PostgreSQL) when set, otherwise local SQLite.
# ---------------------------------------------------------------------------
DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static & media files
# ---------------------------------------------------------------------------
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# Django 5.1+ removed STATICFILES_STORAGE; STORAGES is the replacement.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
# Note: Render's free disk is ephemeral, so files uploaded at runtime are lost
# on redeploy. Use Cloudinary / S3 if you need uploads to persist.

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Gemini chatbot
# ---------------------------------------------------------------------------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
# Backup model(s), comma separated, used when the main model is busy or unavailable
GEMINI_FALLBACK_MODELS = os.getenv("GEMINI_FALLBACK_MODELS", "gemini-3.5-flash-lite")
GEMINI_API_BASE = os.getenv(
    "GEMINI_API_BASE", "https://generativelanguage.googleapis.com/v1beta"
)

# ---------------------------------------------------------------------------
# Email (used to send OTP codes)
#   - No credentials      -> code is printed in the terminal (development)
#   - BREVO_API_KEY set   -> sends over HTTPS via Brevo (works on Render free tier)
#   - EMAIL_HOST_USER set -> sends via SMTP (blocked on Render's free tier)
# Brevo needs:  pip install "django-anymail[brevo]"
# ---------------------------------------------------------------------------
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
BREVO_API_KEY = os.getenv("BREVO_API_KEY", "")

if BREVO_API_KEY:
    INSTALLED_APPS += ["anymail"]
    ANYMAIL = {"BREVO_API_KEY": BREVO_API_KEY}
    _default_email_backend = "anymail.backends.brevo.EmailBackend"
elif EMAIL_HOST_USER:
    _default_email_backend = "django.core.mail.backends.smtp.EmailBackend"
else:
    _default_email_backend = "django.core.mail.backends.console.EmailBackend"

EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", _default_email_backend)
EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_USE_TLS = _env_bool("EMAIL_USE_TLS", True)
DEFAULT_FROM_EMAIL = os.getenv(
    "DEFAULT_FROM_EMAIL", EMAIL_HOST_USER or "BluePeak <no-reply@bluepeak.local>"
)

# ---------------------------------------------------------------------------
# SMS (used to send OTP codes): "console" prints the code in the terminal,
# "twilio" sends a real SMS.
# ---------------------------------------------------------------------------
SMS_BACKEND = os.getenv("SMS_BACKEND", "console")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM_NUMBER = os.getenv("TWILIO_FROM_NUMBER", "")

# ---------------------------------------------------------------------------
# OTP verification rules
# ---------------------------------------------------------------------------
OTP_REQUIRED = _env_bool("OTP_REQUIRED", True)  # False = forms work without OTP
OTP_TTL_SECONDS = 600  # a code is valid for 10 minutes
OTP_RESEND_SECONDS = 30  # wait before asking for another code
OTP_MAX_ATTEMPTS = 5  # wrong guesses allowed per code
OTP_MAX_SENDS_PER_TARGET = 5  # codes per phone/email per hour
OTP_MAX_SENDS_PER_IP = 20  # codes per visitor IP per hour
OTP_VERIFIED_SECONDS = 1800  # a verified contact stays valid for 30 minutes
# Development only: show the OTP on the page when email/SMS use the console backend.
# Set OTP_DEV_ECHO=False on Render.
OTP_DEV_ECHO = _env_bool("OTP_DEV_ECHO", True)