"""
Django settings for the Before You Reject Me prototype.

Secrets and environment-specific values are read from a `.env` file
(see `.env.example`). Never commit the real `.env` file.
"""

import os
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"

# Load variables from .env into the environment (does nothing if the file is missing).
load_dotenv(ENV_FILE)


def env_bool(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


# --- Core security settings -------------------------------------------------

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")

# DEBUG is decided automatically:
# - Running on Heroku (it sets DYNO on every running dyno): always OFF, even if
#   DJANGO_DEBUG is set by mistake, so the live site never shows debug pages.
# - Local copy (has a .env file, which is git-ignored and never deployed): ON.
# - Anything else, e.g. the Heroku build step where collectstatic runs and DYNO
#   isn't set yet: OFF, so the build produces the production static files.
# Locally you can still set DJANGO_DEBUG=False in .env to try production mode.
ON_HEROKU = "DYNO" in os.environ
IS_LOCAL = ENV_FILE.exists() and not ON_HEROKU
DEBUG = False if ON_HEROKU else env_bool("DJANGO_DEBUG", IS_LOCAL)

if not SECRET_KEY:
    if DEBUG:
        # Convenience for local development only.
        SECRET_KEY = "dev-only-insecure-key-change-me"
    else:
        raise RuntimeError("DJANGO_SECRET_KEY must be set when DJANGO_DEBUG is off.")

def env_list(name, default=""):
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


# On Heroku set e.g. DJANGO_ALLOWED_HOSTS=your-app.herokuapp.com
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

# Full origins (with https://) allowed to submit forms, e.g. https://your-app.herokuapp.com
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")


# --- Applications -----------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Project apps
    "core",
    "assistant",
    "accounts",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Serves the static files (CSS, JS, images) in production, e.g. on Heroku.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Project-level templates folder (base.html, partials, page templates).
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                # Makes the employer's guide character available on every page.
                "core.context_processors.guide",
                # The four journey steps, for the navigation and progress indicator.
                "core.journey.journey",
                # Tells the chat whether answers come from Claude or demo mode.
                "assistant.context_processors.assistant",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# --- Database ---------------------------------------------------------------
# If DATABASE_URL is set (e.g. the shared Neon PostgreSQL database), use it.
# Otherwise fall back to a local SQLite file, so the app still runs offline
# or for teammates who haven't been given the connection string.

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,        # reuse connections instead of reconnecting every request
            conn_health_checks=True,  # Neon may close idle connections; check before reuse
            ssl_require=True,         # Neon only accepts encrypted connections
        )
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }


AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# --- Internationalisation (UK English, UK time) ------------------------------

LANGUAGE_CODE = "en-gb"
TIME_ZONE = "Europe/London"
USE_I18N = True
USE_TZ = True


# --- Static files -------------------------------------------------------------

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"  # filled by `collectstatic` (Heroku runs it on deploy)

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    # In production WhiteNoise serves compressed files with cache-busting names.
    # In development the plain storage avoids needing to run collectstatic.
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        if DEBUG
        else "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- Sessions, cookies & HTTPS --------------------------------------------------

SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False  # chat.js reads the CSRF token from the cookie
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

if not DEBUG:
    # Heroku's router terminates HTTPS and tells Django via this header.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", True)
    SECURE_HSTS_SECONDS = 3600  # short for a prototype; raise once the domain is settled
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"


# --- Accounts (job seekers only; employers never need to sign in) ---------------

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:my_links"
LOGOUT_REDIRECT_URL = "core:home"

# Slow down password guessing: after this many failed sign-ins (per IP address
# or per email address) further attempts are refused for the lockout period.
LOGIN_MAX_FAILURES = 5
LOGIN_LOCKOUT_SECONDS = 15 * 60


# --- Logging --------------------------------------------------------------------
# Send errors to the console so they appear in `heroku logs`.

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
}


# --- AI assistant (Stage 4) ---------------------------------------------------
# "mock" answers from approved content without calling any external service.
# "anthropic" calls the Claude API from the server; the key never reaches the browser.

AI_PROVIDER = os.getenv("AI_PROVIDER", "mock").strip().lower()
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
AI_MODEL = os.getenv("AI_MODEL", "claude-opus-5-5")
AI_MAX_QUESTION_CHARS = 500
AI_MAX_HISTORY_TURNS = 10
