from pathlib import Path
import os
from datetime import timedelta
import dj_database_url
from django.core.exceptions import ImproperlyConfigured

# ------------------------------------------------------------------------------
# BASE & SECURITY
# ------------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent


def _env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_list(name: str, default=None):
    if default is None:
        default = []
    raw = os.environ.get(name, "")
    parsed = [item.strip() for item in raw.split(",") if item.strip()]
    return parsed or default


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if len(SECRET_KEY) < 32:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY is missing or shorter than 32 characters. "
        "Copy backend/.env.example to backend/.env and set it."
    )
DEBUG = _env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = _env_list("DJANGO_ALLOWED_HOSTS", ["localhost", "127.0.0.1"])

# Set DJANGO_BEHIND_HTTPS_PROXY=True ONLY on a host whose proxy terminates HTTPS, strips any
# client-sent X-Forwarded-Proto and sets it itself (Django 5.2 docs, SECURE_PROXY_SSL_HEADER).
# Off by default so the local production stack works over plain http.
BEHIND_HTTPS_PROXY = _env_bool("DJANGO_BEHIND_HTTPS_PROXY", False)
if BEHIND_HTTPS_PROXY:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_REDIRECT_EXEMPT = [r"^api/health/$"]  # container/host health probes may use plain http
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # shortcut: 1 hour only, because HSTS cannot be undone early. Raise it once the live site is confirmed fine.
    SECURE_HSTS_SECONDS = 3600

# ------------------------------------------------------------------------------
# APPS & MIDDLEWARE
# ------------------------------------------------------------------------------
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third Party
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    # Local
    'core',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'backend.urls'
WSGI_APPLICATION = 'backend.wsgi.application'

# ------------------------------------------------------------------------------
# TEMPLATES (Fixed for Admin)
# ------------------------------------------------------------------------------
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

# ------------------------------------------------------------------------------
# DATABASE & AUTH
# ------------------------------------------------------------------------------
DATABASE_URL = os.environ.get('DATABASE_URL')

if DATABASE_URL:
    DATABASES = {
        'default': dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,
            ssl_require=_env_bool("DATABASE_SSL_REQUIRE", False),
        )
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

_num_proxies = os.environ.get("THROTTLE_NUM_PROXIES", "").strip()

REST_FRAMEWORK = {
    # Throttle counters live in Django's default per-process local-memory cache (decision D-008).
    'DEFAULT_THROTTLE_RATES': {
        'login': os.environ.get('THROTTLE_LOGIN', '10/min'),
        'refresh': os.environ.get('THROTTLE_REFRESH', '10/min'),
        'register': os.environ.get('THROTTLE_REGISTER', '10/min'),
    },
    # Number of proxies in front of the API; unset = DRF default (decision D-012).
    'NUM_PROXIES': int(_num_proxies) if _num_proxies else None,
    # JSON only: no browsable API, so production needs no static files (and no WhiteNoise).
    'DEFAULT_RENDERER_CLASSES': ('rest_framework.renderers.JSONRenderer',),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ),
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=1),
    'AUTH_HEADER_TYPES': ('Bearer',),
    'TOKEN_OBTAIN_SERIALIZER': 'core.serializers.LoginSerializer',
}

# ------------------------------------------------------------------------------
# CORS & FILE HANDLING
# ------------------------------------------------------------------------------
CORS_ALLOWED_ORIGINS = _env_list("CORS_ALLOWED_ORIGINS", ["http://localhost:5173"])
CORS_ALLOW_ALL_ORIGINS = _env_bool("CORS_ALLOW_ALL_ORIGINS", False)
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = _env_list(
    "CSRF_TRUSTED_ORIGINS",
    ["http://localhost:5173", "http://127.0.0.1:5173"],
)

# Django request-size limits (10MB); the CSV upload itself is capped at 2 MB in the serializer
DATA_UPLOAD_MAX_MEMORY_SIZE = 10485760
FILE_UPLOAD_MAX_MEMORY_SIZE = 10485760

# ------------------------------------------------------------------------------
# STATIC & MEDIA (Shared with Celery via Docker Volumes)
# ------------------------------------------------------------------------------
STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'static')

MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# ------------------------------------------------------------------------------
# INTERNATIONALIZATION
# ------------------------------------------------------------------------------
LANGUAGE_CODE = 'en-us'
# The server's "day" (month totals, insight day count, demo seed) is India's. Django exports this to the
# process, so date.today() follows it. Stored DateFields are plain dates; DateTimes stay UTC (USE_TZ).
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

# ------------------------------------------------------------------------------
# CELERY (Docker Redis)
# ------------------------------------------------------------------------------
CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", "redis://redis:6379/0")
CELERY_RESULT_BACKEND = os.environ.get("CELERY_RESULT_BACKEND", "redis://redis:6379/0")
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE

# The demo deployment has no Celery worker. Set CSV_IMPORT_ENABLED=False there and the import
# endpoint answers 503 at once instead of queueing work nobody will run.
CSV_IMPORT_ENABLED = _env_bool("CSV_IMPORT_ENABLED", True)

# The seed_demo command does nothing unless this is True (set on the demo host only).
SEED_DEMO = _env_bool("SEED_DEMO", False)

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'