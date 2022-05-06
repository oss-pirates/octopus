import logging

from .base import *
from .base import env

SECRET_KEY = env("DJANGO_SECRET_KEY", default="abcdefg")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["*"])
OCTOPUS_ENV = env.str("OCTOPUS_ENV", default="test")
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
DATABASES["default"]["ATOMIC_REQUESTS"] = False
MIDDLEWARE += ["api.middleware.token_authorization"]

codegen_logger = logging.getLogger("codegen")
codegen_logger.setLevel(logging.WARNING)
