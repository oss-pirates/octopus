from .base import *
from .base import env

"""
This file COPY & PASTED into projects pj_octopus, pj_onboarding and pj_directory.
Make changes also there!
"""

# GENERAL
# ------------------------------------------------------------------------------
DEBUG = env.bool("DJANGO_DEBUG", default=True)
SECRET_KEY = env("DJANGO_SECRET_KEY", default="58as*987asd4omcvJKLDShj")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["*"])
OCTOPUS_ENV = env.str("OCTOPUS_ENV", default="dev")
# MIDDLEWARE += ["shared.middleware.execution_stats"]
