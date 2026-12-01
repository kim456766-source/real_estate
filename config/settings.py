"""
Theo Property - Django settings.
All secrets and environment-specific values come from environment variables (.env).
"""
import os
import sys
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name, default=False):
    return os.getenv(name, str(default)).lower() in ("1", "true", "yes", "on")


SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-change-me")
DEBUG = env_bool("DEBUG", True)
ALLOWED_HOSTS = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
# Render sets this automatically to the site's address (e.g. theo-property.onrender.com)
RENDER_EXTERNAL_HOSTNAME = os.getenv("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_EXTERNAL_HOSTNAME}")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # Third party
    "rest_framework",
    "rest_framework.authtoken",
    "django_filters",
    # Local apps
    "core",
    "accounts",
    "properties",
    "inquiries",
    "appointments",
    "favorites",
    "payments",
    "notifications",
    "blog",
    "pages",
    "dashboard",
    "api",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # serves static files in production
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "core.middleware.NoCachePrivatePagesMiddleware",
    "core.middleware.ForcePasswordChangeMiddleware",
    "core.middleware.HousekeepingMiddleware",
    "core.middleware.VisitTrackingMiddleware",
]

ROOT_URLCONF = "config.urls"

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
                "core.context_processors.site_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Database: PostgreSQL via DATABASE_URL, e.g.
#   DATABASE_URL=postgres://theo:password@localhost:5432/theo_property
# Falls back to SQLite when DATABASE_URL is not set (quick local development).
DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
        conn_health_checks=True,  # reuse the connection between requests, but reconnect if it was dropped
    )
}
# Every request runs in one database transaction: if anything fails half-way, nothing half-saved is kept.
DATABASES["default"]["ATOMIC_REQUESTS"] = True

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:after_login"
AUTHENTICATION_BACKENDS = ["accounts.backends.EmailOrUsernameBackend"]  # sign in with username or email
LOGOUT_REDIRECT_URL = "pages:home"

LANGUAGE_CODE = "en"  # default language
# Website languages. The visitor's phone language is used when it is one of these (else English);
# the language menu in the top bar changes it (remembered in a cookie). Translations: locale/<code>/.
from django.utils.translation import gettext_lazy as _  # noqa: E402
# English only for now. French / Kinyarwanda / Swahili translations are kept in locale/ (switched off):
# to turn them back on, add the languages here and "django.middleware.locale.LocaleMiddleware" to MIDDLEWARE.
LANGUAGES = [("en", _("English"))]
LOCALE_PATHS = [BASE_DIR / "locale"]
LANGUAGE_COOKIE_NAME = "tp_language"
LANGUAGE_COOKIE_AGE = 365 * 24 * 60 * 60
# Django doesn't know Kinyarwanda yet: add it (name shown in the language menu)
import django.conf.locale  # noqa: E402
django.conf.locale.LANG_INFO.setdefault("rw", {"bidi": False, "code": "rw", "name": "Kinyarwanda",
                                               "name_local": "Ikinyarwanda"})
TIME_ZONE = "Africa/Kigali"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
# Static files are compressed and given cache-busting names by WhiteNoise.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
WHITENOISE_MANIFEST_STRICT = False  # a missing static file must not crash a page

# Upload limits (secure image uploads)
DATA_UPLOAD_MAX_MEMORY_SIZE = 25 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
# Photos: no size limit in MB (0 = unlimited). Every photo is shrunk to 1600px JPEG before it is stored.
MAX_IMAGE_SIZE_MB = int(os.getenv("MAX_IMAGE_SIZE_MB", "0"))

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Django REST Framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.TokenAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticatedOrReadOnly"],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 12,
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {"anon": "200/hour", "user": "2000/hour"},
    # Clean JSON errors, never a stack trace (api/exceptions.py)
    "EXCEPTION_HANDLER": "api.exceptions.api_exception_handler",
}

# Email (Gmail / Brevo / SendGrid via SMTP).
# Real sending starts automatically once EMAIL_HOST_PASSWORD is set; until then emails print in the terminal.
EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "").replace(" ", "")
if EMAIL_HOST_PASSWORD.upper().startswith("YOUR_"):  # the placeholder from the instructions, not a real password
    EMAIL_HOST_PASSWORD = ""
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_TIMEOUT = 15
# Brevo sends over HTTPS. Use it in production: Render's free plan blocks SMTP (ports 25/465/587).
BREVO_API_KEY = os.getenv("BREVO_API_KEY", "").strip()
if BREVO_API_KEY:
    INSTALLED_APPS += ["anymail"]
    ANYMAIL = {"BREVO_API_KEY": BREVO_API_KEY}
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND") or (
    "anymail.backends.brevo.EmailBackend" if BREVO_API_KEY
    else "django.core.mail.backends.smtp.EmailBackend" if EMAIL_HOST_PASSWORD
    else "django.core.mail.backends.console.EmailBackend")
# Gmail only sends "from" the account you log in with.
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL") or (
    f"Theo Property <{EMAIL_HOST_USER}>" if EMAIL_HOST_USER else "Theo Property <no-reply@theoproperty.rw>")
SERVER_EMAIL = DEFAULT_FROM_EMAIL
# Sign in with Google (staff only: agents/admins whose account email matches their Google email).
# The button appears once both the client ID and a real client secret are set.
GOOGLE_OAUTH_CLIENT_ID = os.getenv("GOOGLE_OAUTH_CLIENT_ID", "").strip()
GOOGLE_OAUTH_CLIENT_SECRET = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()
if GOOGLE_OAUTH_CLIENT_SECRET.upper().startswith(("PASTE_", "YOUR_")):  # placeholder, not a real secret
    GOOGLE_OAUTH_CLIENT_SECRET = ""
GOOGLE_OAUTH_REDIRECT_URI = os.getenv("GOOGLE_OAUTH_REDIRECT_URI", "").strip()
GOOGLE_LOGIN_ENABLED = bool(GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET)

# Inbox that receives support messages (also editable in Dashboard > Settings > Email)
SUPPORT_EMAIL = os.getenv("SUPPORT_EMAIL", "")
# Sign-in alerts (accounts/login_alerts.py): every successful or refused sign-in is emailed to this
# administrator address AND to the account owner's own email.
# Set it in .env (kept private); falls back to the Gmail account the site sends from.
LOGIN_ALERT_EMAIL = os.getenv("LOGIN_ALERT_EMAIL") or EMAIL_HOST_USER
LOGIN_ALERTS_ENABLED = env_bool("LOGIN_ALERTS_ENABLED", True)
# Sign-in verification: after the correct password, a 6-digit code is emailed and must be entered.
# Emergency switch: set LOGIN_EMAIL_CODE=False (e.g. on Render) if email ever stops working, so nobody is locked out.
LOGIN_EMAIL_CODE = env_bool("LOGIN_EMAIL_CODE", True)
# Send in the background so sign-in stays fast (but in order during `manage.py test`).
LOGIN_ALERTS_ASYNC = env_bool("LOGIN_ALERTS_ASYNC", "test" not in sys.argv[1:2])

# Listing promotion (see properties/ranking.py)
HOT_DEAL_MAX_DAYS = 180         # an admin can make a listing a hot deal for up to this many days at a time
NEW_LISTING_DAYS = 7             # "New" badge for a week
TRENDING_COUNT = 6               # how many listings get the "Trending" badge
INQUIRY_RETENTION_DAYS = 365     # conversations are deleted a year after their last message (admins keep a year of history)
LISTING_CHECK_DAYS = 30          # remind the agent (or admins) to repost or remove a listing this old
LISTING_REMIND_AGAIN_DAYS = 7    # ...and again every week until they act on it

# External services
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")
SITE_WHATSAPP_NUMBER = os.getenv("SITE_WHATSAPP_NUMBER", "250789567752")
SITE_NAME = "Theo Property"
# The website's public address, used for buttons and links inside emails (no trailing slash).
SITE_URL = os.getenv("SITE_URL", f"https://{RENDER_EXTERNAL_HOSTNAME}" if RENDER_EXTERNAL_HOSTNAME
                     else "http://localhost:8000").rstrip("/")

# Cloudinary (optional): set CLOUDINARY_URL and `pip install django-cloudinary-storage`
CLOUDINARY_URL = os.getenv("CLOUDINARY_URL", "")
if CLOUDINARY_URL and "test" not in sys.argv[1:2]:  # tests never upload to the real Cloudinary account
    INSTALLED_APPS += ["cloudinary_storage", "cloudinary"]
    STORAGES["default"] = {"BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage"}

# Mobile money (future integration - credentials come from the provider after approval)
MTN_MOMO = {
    "BASE_URL": os.getenv("MTN_MOMO_BASE_URL", "https://sandbox.momodeveloper.mtn.com"),
    "SUBSCRIPTION_KEY": os.getenv("MTN_MOMO_SUBSCRIPTION_KEY", ""),
    "API_USER": os.getenv("MTN_MOMO_API_USER", ""),
    "API_KEY": os.getenv("MTN_MOMO_API_KEY", ""),
    "TARGET_ENV": os.getenv("MTN_MOMO_TARGET_ENV", "sandbox"),
}
AIRTEL_MONEY = {
    "BASE_URL": os.getenv("AIRTEL_BASE_URL", "https://openapiuat.airtel.africa"),
    "CLIENT_ID": os.getenv("AIRTEL_CLIENT_ID", ""),
    "CLIENT_SECRET": os.getenv("AIRTEL_CLIENT_SECRET", ""),
}

# Production security
if not DEBUG:
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_FAILURE_VIEW = "core.views.csrf_failure"
# Limit what one request may send (stops huge form posts filling memory/the database)
DATA_UPLOAD_MAX_NUMBER_FIELDS = 400
DATA_UPLOAD_MAX_NUMBER_FILES = 25
# Only set this to True when the site runs behind your own proxy/load balancer (Nginx, Render, Railway...),
# otherwise visitors could fake their IP address to get around the spam and login limits.
TRUST_X_FORWARDED_FOR = env_bool("TRUST_X_FORWARDED_FOR", False)

# Logging: errors and security warnings are written to logs/ (and the terminal), never shown to visitors.
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "plain": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"},
    },
    "filters": {"require_debug_false": {"()": "django.utils.log.RequireDebugFalse"}},
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "plain"},
        "errors_file": {"class": "logging.handlers.RotatingFileHandler", "filename": LOG_DIR / "errors.log",
                        "maxBytes": 5 * 1024 * 1024, "backupCount": 5, "level": "ERROR",
                        "formatter": "plain", "encoding": "utf-8", "delay": True},
        "security_file": {"class": "logging.handlers.RotatingFileHandler", "filename": LOG_DIR / "security.log",
                          "maxBytes": 5 * 1024 * 1024, "backupCount": 5, "level": "WARNING",
                          "formatter": "plain", "encoding": "utf-8", "delay": True},
        "mail_admins": {"class": "django.utils.log.AdminEmailHandler", "level": "ERROR",
                        "filters": ["require_debug_false"]},
    },
    "root": {"handlers": ["console", "errors_file"], "level": "WARNING"},
    "loggers": {
        "django.request": {"handlers": ["console", "errors_file", "mail_admins"], "level": "ERROR", "propagate": False},
        "django.security": {"handlers": ["console", "security_file"], "level": "WARNING", "propagate": False},
        "theo.security": {"handlers": ["console", "security_file"], "level": "WARNING", "propagate": False},
    },
}
ADMINS = [("Theo Property", os.getenv("ADMIN_ERROR_EMAIL"))] if os.getenv("ADMIN_ERROR_EMAIL") else []

# Android app (APK built from the website with PWABuilder, see private/android/build_apk.py).
# The APK is downloaded from /app/. ANDROID_APP_SHA256 is the PUBLIC fingerprint of the signing key: Android
# checks /.well-known/assetlinks.json for it, so the app opens full-screen (no browser bar).
ANDROID_APP_PACKAGE = "rw.theoproperty.app"
ANDROID_APP_SHA256 = os.getenv("ANDROID_APP_SHA256",
    "2C:C8:FA:59:F2:7A:F6:49:24:A8:F8:A1:A9:9E:C9:D4:9E:B4:12:8F:EF:7F:42:3F:93:8E:5A:11:6C:07:FF:33")
ANDROID_APK_FILE = "app/theo-property.apk"  # inside static/
import mimetypes  # noqa: E402  (so the APK is served as an Android app, not as a zip)
mimetypes.add_type("application/vnd.android.package-archive", ".apk")
# WhiteNoise serves static files with its own type list: make sure the APK is sent as an Android app
WHITENOISE_MIMETYPES = {".apk": "application/vnd.android.package-archive"}
