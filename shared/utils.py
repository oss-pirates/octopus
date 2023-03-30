from django.conf import settings


def running_in_octopus_admin():
    return settings.PROJECT_NAME == "pj_octopus"


def running_in_test_env():
    return settings.OCTOPUS_ENV in ["dev", "test"]
