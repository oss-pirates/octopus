from django.apps import AppConfig


class SyncConfig(AppConfig):
    name = "sync"
    verbose_name = "synchronizace"

    def ready(self):
        from . import signals
