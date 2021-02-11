from django.conf import settings


def running_in_test_env():
    return settings.OCTOPUS_ENV in ["dev", "test"]
