from smtplib import SMTPRecipientsRefused

from celery import shared_task
from celery.utils.log import get_task_logger
from django.conf import settings
from django.utils.timezone import now

from organization.models import Team
from people.models import Person
from sync.connections import pelikan_api, zulip_api_messages, zulip_api_voting

from .models import (
    Message,
    MessagePersonRecipient,
    MessageTeamRecipient,
    VotingMessage,
    VotingMessageRecipient,
)
from .utils import cleanup_phone, phone_is_valid

logger = get_task_logger(__name__)


@shared_task(
    bind=True, autoretry_for=(Exception,), max_retries=None, retry_backoff=True
)
def send_message(self, message_id):
    if not settings.SEND_MESSAGES:
        logger.warning(
            "Tried to send message when sending messages is disabled.",
            extra={"message_id": message_id},
        )
        return

    message = Message.objects.get(id=message_id)

    if message.by_email:
        for person_id in (
            message.get_email_recipients().order_by("?").values_list("id", flat=True)
        ):
            send_message_by_email.delay(message.id, person_id)

    if message.by_zulip:
        for person_id in (
            message.get_zulip_recipients().order_by("?").values_list("id", flat=True)
        ):
            send_message_by_zulip.delay(message.id, person_id)

    if message.by_team_zulip:
        for team in message.get_team_zulip_recipients():
            send_message_by_team_zulip.delay(message.id, team.id)

    if message.by_sms_info:
        for person_id in (
            message.get_sms_info_recipients().order_by("?").values_list("id", flat=True)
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

    success = zulip_api_messages.send_message_to_user(
        person.zulip_id, message.body_with_subject_and_user
    )
    if success:
        recipient.sent_by_zulip = True
        recipient.save(update_fields=["sent_by_zulip"])
    else:
        user = zulip_api_messages.get_user(person.zulip_id)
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

    success = zulip_api_messages.send_message_to_stream(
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

    if message.by_sms_info and recipient.sent_by_sms_info:
        return

    if message.by_sms_for_cf and recipient.sent_by_sms_for_cf:
        return

    success = pelikan_api.send_sms(phone, message.sms_body)

    if success:
        if message.by_sms_info:
            recipient.sent_by_sms_info = True
            recipient.save(update_fields=["sent_by_sms_info"])
        if message.by_sms_for_cf:
            recipient.sent_by_sms_for_cf = True
            recipient.save(update_fields=["sent_by_sms_for_cf"])
    else:
        logger.warning(
            "SMS message for Person failed. Retrying.",
            extra={"person": str(person), "message_id": message_id},
        )
        self.retry()


@shared_task(
    bind=True, autoretry_for=(Exception,), max_retries=None, retry_backoff=True
)
def send_voting_message(self, message_id):
    if not settings.SEND_MESSAGES:
        logger.warning(
            "Tried to send voting message when sending messages is disabled.",
            extra={"voting_message_id": message_id},
        )
        return

    message = VotingMessage.objects.get(id=message_id)

    if message.by_email:
        for person_id in (
            message.get_email_recipients().order_by("?").values_list("id", flat=True)
        ):
            send_voting_message_by_email.delay(message.id, person_id)

    if message.by_zulip:
        for person_id in (
            message.get_zulip_recipients().order_by("?").values_list("id", flat=True)
        ):
            send_voting_message_by_zulip.delay(message.id, person_id)


@shared_task(
    bind=True, autoretry_for=(Exception,), max_retries=None, retry_backoff=True
)
def send_voting_message_sms(self, message_id):
    if not settings.SEND_MESSAGES:
        logger.warning(
            "Tried to send voting message SMS when sending messages is disabled.",
            extra={"voting_message_id": message_id},
        )
        return

    message = VotingMessage.objects.get(id=message_id)

    if message.by_sms_voting:
        for person_id in (
            message.get_sms_voting_recipients()
            .order_by("?")
            .values_list("id", flat=True)
        ):
            send_voting_message_by_sms.delay(message.id, person_id)


@shared_task(
    bind=True, autoretry_for=(Exception,), max_retries=None, retry_backoff=True
)
def send_voting_message_by_email(self, message_id, person_id):
    message = VotingMessage.objects.select_related("user__person").get(id=message_id)
    person = Person.objects.get(id=person_id)

    recipient = VotingMessageRecipient.objects.get(
        voting_message=message, person=person
    )
    if recipient.sent_by_email:
        return

    email = message.make_email_message(person)
    try:
        email.send()
    except SMTPRecipientsRefused:
        logger.warning(
            "Can't deliver email. SMTP recipient refused.",
            extra={"person": str(person), "voting_message_id": message_id},
            exc_info=True,
        )
        return
    except:
        logger.warning(
            "Email message for Person failed. Retrying.",
            extra={"person": str(person), "voting_message_id": message_id},
            exc_info=True,
        )
        self.retry()

    recipient.sent_by_email = True
    recipient.save(update_fields=["sent_by_email"])


@shared_task(
    bind=True, autoretry_for=(Exception,), max_retries=None, retry_backoff=True
)
def send_voting_message_by_zulip(self, message_id, person_id):
    message = VotingMessage.objects.get(id=message_id)
    person = Person.objects.get(id=person_id)

    if not person.zulip_id:
        logger.error(
            "Zulip message for Person without Zulip ID",
            extra={"person": str(person), "voting_message_id": message_id},
        )
        return

    recipient = VotingMessageRecipient.objects.get(
        voting_message=message, person=person
    )
    if recipient.sent_by_zulip:
        return

    success = zulip_api_voting.send_message_to_user(
        person.zulip_id, message.body_with_subject_and_user
    )
    if success:
        recipient.sent_by_zulip = True
        recipient.save(update_fields=["sent_by_zulip"])
    else:
        user = zulip_api_voting.get_user(person.zulip_id)
        if user and not user["is_active"]:
            return

        logger.warning(
            "Zulip message for Person failed. Retrying.",
            extra={"person": str(person), "voting_message_id": message_id},
        )
        self.retry()


@shared_task(
    bind=True, autoretry_for=(Exception,), max_retries=None, retry_backoff=True
)
def send_voting_message_by_sms(self, message_id, person_id):
    message = VotingMessage.objects.get(id=message_id)
    person = Person.objects.get(id=person_id)

    phone = cleanup_phone(person.phone)
    if not phone_is_valid(phone):
        logger.error(
            "SMS message for Person with invalid phone.",
            extra={
                "person": str(person),
                "voting_message_id": message_id,
                "phone": person.phone,
            },
        )
        return

    recipient = VotingMessageRecipient.objects.get(
        voting_message=message, person=person
    )

    if recipient.sent_by_sms_voting:
        return

    success = pelikan_api.send_sms(phone, message.sms_body)

    if success:
        recipient.sent_by_sms_voting = True
        recipient.save(update_fields=["sent_by_sms_voting"])
    else:
        logger.warning(
            "SMS message for Person failed. Retrying.",
            extra={"person": str(person), "voting_message_id": message_id},
        )
        self.retry()


@shared_task
def send_scheduled_messages():
    if not settings.SEND_MESSAGES:
        logger.warning(
            "Tried to send scheduled messages when sending messages is disabled."
        )
        return

    dt_now = now()

    for message in Message.objects.filter(
        sent_at=None, is_scheduled=True, schedule_send_at__lte=dt_now
    ):
        try:
            message.send()
        except ValueError:
            logger.error(
                "Scheduled message send failed",
                extra={"message_id": message.id},
                exc_info=True,
            )

    for message in VotingMessage.objects.filter(
        sent_at=None, is_scheduled=True, schedule_send_at__lte=dt_now
    ):
        try:
            message.send(dt_now=dt_now)
        except ValueError:
            logger.error(
                "Scheduled voting message send failed",
                extra={"voting_message_id": message.id},
                exc_info=True,
            )

    for message in VotingMessage.objects.filter(
        sms_sent_at=None, is_sms_scheduled=True, sms_schedule_send_at__lte=dt_now
    ):
        try:
            message.send_sms(dt_now=dt_now)
        except ValueError:
            logger.error(
                "Scheduled voting message SMS send failed",
                extra={"voting_message_id": message.id},
                exc_info=True,
            )
