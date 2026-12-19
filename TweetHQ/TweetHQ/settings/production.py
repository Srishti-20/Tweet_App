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

# HTTPS security
SECURE_SSL_REDIRECT = True

# Cookie security
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True

# Browser security
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"