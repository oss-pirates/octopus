from django.apps import AppConfig


class UsersConfig(AppConfig):
    name = "users"
    verbose_name = "uživatelé"

    def ready(self):
        from . import signals
