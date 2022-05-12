from pj_octopus.settings.base import *

PROJECT_NAME = "pj_api"
ROOT_URLCONF = "pj_api.urls"
WSGI_APPLICATION = None
LOGIN_URL = "/"
FORMAT_MODULE_PATH = None
DATABASES["default"]["ATOMIC_REQUESTS"] = False
MIDDLEWARE += ["api.middleware.token_authorization"]

# STRAWBERRY
# ------------------------------------------------------------------------------
STRAWBERRY_DJANGO_RELAY_MAX_RESULTS = None
