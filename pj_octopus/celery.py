import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pj_octopus.settings.dev")

app = Celery("octopus")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@app.task(bind=True, name="debug_task")
def debug_task(self):
    print(f"Request: {self.request!r}")
