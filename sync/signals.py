import json

from django.conf import settings
from django.db import connection
from django.db.models.signals import post_save


def send_notification(channel, payload):
    with connection.cursor() as cursor:
        cursor.execute(f'NOTIFY "{channel}", %s;', [json.dumps(payload)])


def notify_insert_or_update(sender, instance, created, **kwargs):
    event = "insert" if created else "update"
    channel = f"{connection.settings_dict['NAME']}.{instance._meta.db_table}.{event}"
    payload = {"pk": instance.pk}
    send_notification(channel, payload)


if settings.OCTOPUS_ENV != "test":
    post_save.connect(notify_insert_or_update)
