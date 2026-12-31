"""Settings for the JuvenSight Initiative website.

Passwords and secret keys are never written in this file. They come from
environment variables or from a ".env" file in the project folder, which is
never shared. See ".env.example" for the names of the settings.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv


# Paths

BASE_DIR = Path(__file__).resolve().parent.parent


# Settings stored outside the code

# Reads a ".env" file in the project folder, if there is one.
load_dotenv(BASE_DIR / ".env")


def setting_list(name):
    """Read a setting written as a list separated by commas."""
    return [part.strip() for part in os.environ.get(name, "").split(",") if part.strip()]



# Security

DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"

# Only for a developer's computer. The live website must set DJANGO_SECRET_KEY.
DEVELOPMENT_ONLY_KEY = "for-development-only"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY") or DEVELOPMENT_ONLY_KEY

ALLOWED_HOSTS = setting_list("DJANGO_ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = setting_list("DJANGO_CSRF_TRUSTED_ORIGINS")

if DEBUG and not ALLOWED_HOSTS:
    # On a developer's computer the site may be shown at any address.
    ALLOWED_HOSTS = ["*"]

# Settings for the live website only.
if not DEBUG:
    if SECRET_KEY == DEVELOPMENT_ONLY_KEY:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set when the website is live.")
    if not ALLOWED_HOSTS:
        raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS must be set when the website is live.")

    # The hosting service stands in front of the website and speaks HTTPS on
    # its side, passing requests to us as plain HTTP. These two settings let
    # Django recognise those forwarded requests, so secure cookies work and
    # links carry the website's own address. The service already sends visitors
    # to HTTPS, so the website does not need to redirect them itself.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    USE_X_FORWARDED_HOST = True

    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30  # 30 days
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True


# Applications that make up the site

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "pages",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Serves the style, script and image files when the website is live.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "juvensight.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "pages.context_processors.donation_settings",
            ],
        },
    },
]

WSGI_APPLICATION = "juvensight.wsgi.application"


# Database: one file, backed up by copying it

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        # The hosting service gives the live website a temporary storage folder
        # and points DJANGO_DB_PATH at it in its start script.
        "NAME": os.environ.get("DJANGO_DB_PATH", BASE_DIR / "db.sqlite3"),
    }
}


# Passwords for staff accounts

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# Language and time zone

LANGUAGE_CODE = "en-gb"
TIME_ZONE = "Africa/Kampala"
USE_I18N = True
USE_TZ = True


# Styles, scripts and images ("static files")

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
# Filled in by "python manage.py collectstatic" when preparing the live website.
STATIC_ROOT = BASE_DIR / "staticfiles"

# Uploaded images are stored separately from code-managed static files.
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"


# Default type for numbered database entries

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Donations (Flutterwave) — keys always live in .env, never in code.

FLUTTERWAVE_SECRET_KEY = os.environ.get("FLUTTERWAVE_SECRET_KEY", "")
FLUTTERWAVE_PUBLIC_KEY = os.environ.get("FLUTTERWAVE_PUBLIC_KEY", "")
FLUTTERWAVE_WEBHOOK_SECRET = os.environ.get("FLUTTERWAVE_WEBHOOK_SECRET", "")
SITE_BASE_URL = os.environ.get("SITE_BASE_URL", "http://127.0.0.1:8001").rstrip("/")
USD_TO_UGX_RATE = int(os.environ.get("USD_TO_UGX_RATE", "4346"))
