import os
from .base import *
from django.core.exceptions import ImproperlyConfigured

# Production configuration
DEBUG = False

ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "").split()

if not ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "ALLOWED_HOSTS must be configured in production"
    )

# Require PostgreSQL in production
if (
    not os.getenv("DATABASE_URL")
    or DATABASES["default"]["ENGINE"]
    != "django.db.backends.postgresql"
):
    raise ImproperlyConfigured(
        "A PostgreSQL DATABASE_URL is required in production"
    )

# HTTPS security
SECURE_SSL_REDIRECT = True

# Cookie security
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True

# Browser security
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"