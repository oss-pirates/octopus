import os

from celery import Celery
from celery.schedules import crontab
from django.core import management

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pj_octopus.settings.dev")

app = Celery("octopus")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@app.task(bind=True, name="debug_task")
def debug_task(self):
    print(f"Request: {self.request!r}")


@app.task
def clear_sessions():
    management.call_command("clearsessions")


@app.task
def clean_duplicate_history():
    management.call_command("clean_duplicate_history", "-m", "90", "--auto")


app.conf.beat_schedule = {
    "clear_sessions": {
        "task": "pj_octopus.celery.clear_sessions",
        "schedule": crontab(hour=3, minute=13),
    },
    "clean_duplicate_history": {
        "task": "pj_octopus.celery.clean_duplicate_history",
        "schedule": crontab(minute=3),
    },
}
