from smtplib import SMTPRecipientsRefused
from urllib.parse import urljoin

import requests
from celery import shared_task
from celery.utils.log import get_task_logger
from django.conf import settings

from organization.models import Team
from people.models import Person
from sync.connections import zulip_api

from .models import Message, MessagePersonRecipient, MessageTeamRecipient
from .utils import cleanup_phone, phone_is_valid

logger = get_task_logger(__name__)


@shared_task(
    bind=True, autoretry_for=(Exception,), max_retries=None, retry_backoff=True
)
def send_message(self, message_id):
    message = Message.objects.get(id=message_id)

    if message.by_email:
        for person_id in (
            message.person_recipients.all().order_by("?").values_list("id", flat=True)
        ):
            send_message_by_email.delay(message.id, person_id)

    if message.by_zulip:
        for person_id in (
            message.person_recipients.exclude(zulip_id=None)
            .order_by("?")
            .values_list("id", flat=True)
        ):
            send_message_by_zulip.delay(message.id, person_id)

    if message.by_team_zulip:
        for team in message.team_recipients.exclude(zulip_id=None):
            send_message_by_team_zulip.delay(message.id, team.id)

    if message.by_sms_informations:
        for person_id in (
            message.get_sms_informations_recipients()
            .order_by("?")
            .values_list("id", flat=True)
        ):
            send_message_by_sms.delay(message.id, person_id)

    if message.by_sms_for_cf:
        for person_id in (
            message.get_sms_for_cf_recipients()
            .order_by("?")
            .values_list("id", flat=True)
        ):
            send_message_by_sms.delay(message.id, person_id)


@shared_task(
    bind=True, autoretry_for=(Exception,), max_retries=None, retry_backoff=True
)
def send_message_by_email(self, message_id, person_id):
    message = Message.objects.select_related("user__person").get(id=message_id)
    person = Person.objects.get(id=person_id)

    recipient = MessagePersonRecipient.objects.get(message=message, person=person)
    if recipient.sent_by_email:
        return

    email = message.make_email_message(person)
    try:
        email.send()
    except SMTPRecipientsRefused:
        logger.warning(
            "Can't deliver email. SMTP recipient refused.",
            extra={"person": str(person), "message_id": message_id},
            exc_info=True,
        )
        return
    except:
        logger.warning(
            "Email message for Person failed. Retrying.",
            extra={"person": str(person), "message_id": message_id},
            exc_info=True,
        )
        self.retry()

    recipient.sent_by_email = True
    recipient.save(update_fields=["sent_by_email"])


@shared_task(
    bind=True, autoretry_for=(Exception,), max_retries=None, retry_backoff=True
)
def send_message_by_zulip(self, message_id, person_id):
    message = Message.objects.get(id=message_id)
    person = Person.objects.get(id=person_id)

    if not person.zulip_id:
        logger.error(
            "Zulip message for Person without Zulip ID",
            extra={"person": str(person), "message_id": message_id},
        )
        return

    recipient = MessagePersonRecipient.objects.get(message=message, person=person)
    if recipient.sent_by_zulip:
        return

    success = zulip_api.send_message_to_user(
        person.zulip_id, message.body_with_subject_and_user
    )
    if success:
        recipient.sent_by_zulip = True
        recipient.save(update_fields=["sent_by_zulip"])
    else:
        user = zulip_api.get_user(person.zulip_id)
        if user and not user["is_active"]:
            return

        logger.warning(
            "Zulip message for Person failed. Retrying.",
            extra={"person": str(person), "message_id": message_id},
        )
        self.retry()


@shared_task(
    bind=True, autoretry_for=(Exception,), max_retries=None, retry_backoff=True
)
def send_message_by_team_zulip(self, message_id, team_id):
    message = Message.objects.get(id=message_id)
    team = Team.objects.get(id=team_id)

    if not team.zulip_id:
        logger.error(
            "Zulip message for Team without Zulip ID",
            extra={"team": str(team), "team_id": team_id, "message_id": message_id},
        )
        return

    recipient = MessageTeamRecipient.objects.get(message=message, team=team)
    if recipient.sent_by_zulip:
        return

    # other team may have the same channel
    if MessageTeamRecipient.objects.filter(
        message=message, team__zulip_id=team.zulip_id, sent_by_zulip=True
    ).exists():
        recipient.sent_by_zulip = True
        recipient.save(update_fields=["sent_by_zulip"])
        return

    success = zulip_api.send_message_to_stream(
        team.zulip_id, message.body_with_subject_and_user
    )
    if success:
        recipient.sent_by_zulip = True
        recipient.save(update_fields=["sent_by_zulip"])
    else:
        logger.warning(
            "Zulip message for Team failed. Retrying.",
            extra={"team": str(team), "team_id": team_id, "message_id": message_id},
        )
        self.retry()


@shared_task(
    bind=True, autoretry_for=(Exception,), max_retries=None, retry_backoff=True
)
def send_message_by_sms(self, message_id, person_id):
    message = Message.objects.get(id=message_id)
    person = Person.objects.get(id=person_id)

    phone = cleanup_phone(person.phone)
    if not phone_is_valid(phone):
        logger.error(
            "SMS message for Person with invalid phone.",
            extra={
                "person": str(person),
                "message_id": message_id,
                "phone": person.phone,
            },
        )
        return

    recipient = MessagePersonRecipient.objects.get(message=message, person=person)

    if message.by_sms_informations and recipient.sent_by_sms_informations:
        return

    if message.by_sms_for_cf and recipient.sent_by_sms_for_cf:
        return

    url = urljoin(settings.SMS_GATE_URL, "/v1/send/to-number")
    payload = {
        "application": settings.SMS_GATE_APPID,
        "token": settings.SMS_GATE_TOKEN,
        "number": phone,
        "payload": message.sms_body,
    }
    response = requests.post(url, json=payload)
    response.raise_for_status()

    if response.status_code == 202:
        if message.by_sms_informations:
            recipient.sent_by_sms_informations = True
            recipient.save(update_fields=["sent_by_sms_informations"])
        if message.by_sms_for_cf:
            recipient.sent_by_sms_for_cf = True
            recipient.save(update_fields=["sent_by_sms_for_cf"])
    else:
        logger.warning(
            "SMS message for Person failed. Retrying.",
            extra={"person": str(person), "message_id": message_id},
        )
        self.retry()
