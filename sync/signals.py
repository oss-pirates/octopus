import json

from django.conf import settings
from django.db import connection
from django.db.models.signals import post_delete, post_save


def send_notification(channel, payload):
    with connection.cursor() as cursor:
        cursor.execute(f'NOTIFY "{channel}", %s;', [json.dumps(payload)])


def notify_insert_or_update(sender, instance, created, **kwargs):
    event = "insert" if created else "update"
    channel = instance._meta.db_table
    payload = {"pk": instance.pk, "event": event}
    send_notification(channel, payload)


def notify_delete(sender, instance, **kwargs):
    channel = instance._meta.db_table
    payload = {"pk": instance.pk, "event": "delete"}
    send_notification(channel, payload)


if settings.SEND_PG_NOTIFICATIONS:
    post_save.connect(notify_insert_or_update)
    post_delete.connect(notify_delete)
