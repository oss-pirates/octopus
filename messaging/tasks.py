from celery import shared_task

from sync.connections import zulip_api

from .models import Message


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def send_message_by_emails(message_id, emails):
    pass


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def send_message_by_zulip(message_id):
    message = Message.objects.get(id=message_id)
    for person in message.get_recipients().exclude(zulip_id=None):
        zulip_api.send_message_to_user(
            person.zulip_id, message.body_with_subject_and_user
        )


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def send_message_by_team_zulip(message_id):
    message = Message.objects.get(id=message_id)
    for team in message.teams.exclude(zulip_id=None):
        zulip_api.send_message_to_stream(
            team.zulip_id, message.body_with_subject_and_user
        )
