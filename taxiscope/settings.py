"""
Django settings for taxiscope project.

All environment-specific values come from the environment (see .env.example).
For more information on this file, see
https://docs.djangoproject.com/en/5.2/topics/settings/
"""

from decimal import Decimal
from pathlib import Path

import environ

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False),
)

# Read .env if present (local dev). In deployed environments, real env vars
# set by the platform take precedence over anything in .env.
environ.Env.read_env(BASE_DIR / ".env")


# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env("SECRET_KEY")

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env("DEBUG")

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

if DEBUG:
    # Django's test client and manage.py test use this host; it is not
    # a real host and is only ever reachable locally.
    ALLOWED_HOSTS += ["testserver"]


# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "zones",
    "accounts",
    "routes",
    "reports",
    "rides",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.gzip.GZipMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "taxiscope.urls"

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
                "rides.context_processors.ride_badge",
                "accounts.restriction.restriction_context",
            ],
        },
    },
]

WSGI_APPLICATION = "taxiscope.wsgi.application"


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases
# Single DATABASE_URL, parsed by django-environ. Uses psycopg (v3) for
# PostgreSQL. No other database backend is supported by this project.

DATABASES = {
    "default": env.db("DATABASE_URL"),
}
DATABASES["default"]["ENGINE"] = "django.db.backends.postgresql"


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation."
        "UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = "static/"

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Referrer policy
# Django's default ("same-origin") strips the Referer header on
# cross-origin requests, including the browser's requests for OSM map
# tiles. OSM's tile servers reject referrer-less requests. This still
# withholds the full URL (query strings, etc.) from other origins.
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"


# Accounts (US10, US11): where sign-in lives and where users land after
# signing in or out. A page that needs an account sends guests to
# LOGIN_URL with ?next= set, and they come back after signing in.
LOGIN_URL = "accounts:signin"
LOGIN_REDIRECT_URL = "zones:map"
LOGOUT_REDIRECT_URL = "zones:map"

# Minimum trips in a day/hour cell before the API shows its statistics
# (see docs/decisions.md, US5 #7). Shared by US5, US6 and US7.
MIN_TRIP_COUNT = 5

# US29 #76: an hour is a "likely surge" hour when its rideshare fare per
# mile is at least this many times the zone's median hour across the week
# (hours with at least MIN_TRIP_COUNT trips). See docs/decisions.md.
SURGE_FARE_PER_MILE_RATIO = Decimal("1.25")

# Directory for collected static files in production (served by the Elastic
# Beanstalk proxy, see .ebextensions/01_static.config)
STATIC_ROOT = BASE_DIR / "staticfiles"


# HTTPS through CloudFront. The AWS environments set BEHIND_HTTPS_PROXY=True;
# local development and tests leave it off. CloudFront terminates HTTPS and
# sends CloudFront-Forwarded-Proto, which tells Django the visitor used https.
BEHIND_HTTPS_PROXY = env.bool("BEHIND_HTTPS_PROXY", default=False)
SECURE_PROXY_SSL_HEADER = (
    ("HTTP_CLOUDFRONT_FORWARDED_PROTO", "https") if BEHIND_HTTPS_PROXY else None
)
SESSION_COOKIE_SECURE = BEHIND_HTTPS_PROXY
CSRF_COOKIE_SECURE = BEHIND_HTTPS_PROXY
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
