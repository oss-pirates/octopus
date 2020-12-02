from django.apps import AppConfig


class OrganizationConfig(AppConfig):
    name = "organization"
    verbose_name = "organizace"

    def ready(self):
        from . import signals
