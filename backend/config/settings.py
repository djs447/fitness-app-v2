"""Django settings for the Fitness App V2 API.

Every value that differs between environments comes from an environment
variable, read with django-environ from the process environment or from the
repository's root `.env`. `.env.example` lists them all.
"""

from datetime import timedelta
from pathlib import Path

import django_stubs_ext
import environ
from celery.schedules import crontab

# Lets Django's generic classes take type arguments at runtime, e.g. UserAdmin[User].
django_stubs_ext.monkeypatch()

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BASE_DIR.parent

env = environ.Env()
# Real environment variables win over the file, so CI and production need no .env.
environ.Env.read_env(REPO_DIR / ".env", overwrite=False)

# ---- Core ---------------------------------------------------------------------

SECRET_KEY: str = env("DJANGO_SECRET_KEY")
DEBUG: bool = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS: list[str] = env.list("DJANGO_ALLOWED_HOSTS", default=[])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "accounts",
    "social",
    "workouts",
    "interactions",
    "profiles",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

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
            ],
        },
    },
]

# ---- Database -----------------------------------------------------------------

DATABASES = {"default": env.db("DATABASE_URL")}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---- Authentication and sessions (ADR-0001) -----------------------------------

AUTH_USER_MODEL = "accounts.User"

# Sign in with a Username or an Email, ignoring case (FR-AUTH-003). The admin uses it too.
AUTHENTICATION_BACKENDS = ["accounts.backends.UsernameOrEmailBackend"]

# Argon2 first: new and upgraded passwords are hashed with it (NFR-SEC-002).
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# A session expires after 2 weeks without activity (NFR-SEC-004): saving on every
# request pushes the expiry forward each time the User is active.
SESSION_COOKIE_AGE = int(timedelta(weeks=2).total_seconds())
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
# The SPA reads the CSRF cookie to send X-CSRFToken, so it cannot be HttpOnly.
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"

# All traffic uses HTTPS (NFR-SEC-001). On by default; local development turns
# it off explicitly in .env.
SECURE_HTTPS: bool = env.bool("DJANGO_SECURE_HTTPS", default=True)
SESSION_COOKIE_SECURE = SECURE_HTTPS
CSRF_COOKIE_SECURE = SECURE_HTTPS
SECURE_SSL_REDIRECT = SECURE_HTTPS
SECURE_HSTS_SECONDS = int(timedelta(days=365).total_seconds()) if SECURE_HTTPS else 0
SECURE_CONTENT_TYPE_NOSNIFF = True

# ---- REST framework -----------------------------------------------------------

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    # Every endpoint requires a signed-in User unless it opts out explicitly
    # (FR-AUTH-009, NFR-SEC-005).
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.MultiPartParser",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Fitness App V2 API",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    # Name shared enums after the domain, not the field that first used them.
    "ENUM_NAME_OVERRIDES": {
        "SignInErrorCodeEnum": "accounts.constants.SignInErrorCode",
        "UnitSystemEnum": "accounts.constants.UnitSystem",
        "VisibilityEnum": "social.constants.Visibility",
        "LengthUnitEnum": "workouts.constants.LengthUnit",
        "MetricKindEnum": "workouts.constants.MetricKind",
        "SpeedDisplayEnum": "workouts.constants.SpeedDisplay",
        "ProcessingStatusEnum": "workouts.constants.ProcessingStatus",
        "WorkoutSourceEnum": "workouts.constants.WorkoutSource",
        "ActivityTypeEnum": "workouts.activity_types.activity_type_choices",
    },
}

# ---- Files --------------------------------------------------------------------

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "var" / "static"

# Original .FIT files live outside any publicly served path and have no URL.
# They are served only by an authenticated view that checks ownership
# (NFR-SEC-006). The production backend is open decision OD-002.
# A relative path resolves from backend/; joining an absolute path keeps it as is.
FIT_FILES_ROOT = BASE_DIR / env("FIT_FILES_ROOT", default="var/fit-files")
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    "fit_files": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
        "OPTIONS": {"location": FIT_FILES_ROOT, "base_url": None},
    },
}

# ---- Cache --------------------------------------------------------------------

# Shared by every process, so the sign-in rate limits (NFR-SEC-003) hold across them.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": env("REDIS_CACHE_URL"),
    },
}

# ---- Celery -------------------------------------------------------------------

CELERY_BROKER_URL: str = env("CELERY_BROKER_URL")
CELERY_TASK_IGNORE_RESULT = True
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_BEAT_SCHEDULE: dict[str, dict[str, object]] = {
    # FR-WKT-009: Failed Workouts and their files are kept for 30 days.
    "delete-old-failed-workouts": {
        "task": "workouts.tasks.delete_old_failed_workouts",
        "schedule": crontab(hour=3, minute=0),
    },
}

# ---- Internationalisation -----------------------------------------------------

LANGUAGE_CODE = "en-us"
# Instants are stored in UTC; each Workout keeps its own IANA time zone.
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
