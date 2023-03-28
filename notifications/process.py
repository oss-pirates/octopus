import logging
from datetime import timedelta

from django.conf import settings

from .models import EmailTemplate, Notification

logger = logging.getLogger()


def resend_notifications():
    for notification in Notification.objects.filter(sent_at=None):
        try:
            notification.send()
        except Exception:
            logger.error("Notification send failed.", exc_info=True)


def _send_email(person, template, context):
    email = Notification.objects.create(
        type=Notification.Type.EMAIL,
        subject=template.subject,
        body=template.render(context),
        recipient=person.registration_email,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        person=person,
    )

    try:
        email.send()
    except Exception:
        logger.error("Email send failed.", exc_info=True)


def send_membership_begin_email(person):
    template = EmailTemplate.objects.get(type=EmailTemplate.Type.MEMBERSHIP_BEGIN)
    context = {"gender": person.gender}
    _send_email(person, template, context)


def send_supporter_begin_email(person):
    template = EmailTemplate.objects.get(type=EmailTemplate.Type.SUPPORTER_BEGIN)
    context = {"gender": person.gender}
    _send_email(person, template, context)


def send_suspension_payment_email(person):
    template = EmailTemplate.objects.get(type=EmailTemplate.Type.MEMBERSHIP_SUSPENSION)
    context = person.payment_instructions()
    context["gender"] = person.gender
    context["deadline"] = person.next_payment + timedelta(
        days=settings.PAYMENT_SUSPENSION_DAYS
    )
    _send_email(person, template, context)


def send_suspension_payment_end_email(person):
    template = EmailTemplate.objects.get(
        type=EmailTemplate.Type.MEMBERSHIP_SUSPENSION_END
    )
    context = person.payment_instructions()
    context["gender"] = person.gender
    _send_email(person, template, context)


def send_payment_notification_email(person):
    template = EmailTemplate.objects.get(type=EmailTemplate.Type.PAYMENT_NOTIFICATION)
    context = person.payment_instructions()
    context["gender"] = person.gender
    _send_email(person, template, context)


def send_payment_reminder_email(person):
    template = EmailTemplate.objects.get(type=EmailTemplate.Type.PAYMENT_REMINDER)
    context = person.payment_instructions()
    context["gender"] = person.gender
    context["deadline"] = person.next_payment + timedelta(
        days=settings.PAYMENT_SUSPENSION_DAYS
    )
    _send_email(person, template, context)


def send_payment_repeated_email(person, payment):
    template = EmailTemplate.objects.get(type=EmailTemplate.Type.PAYMENT_REPEATED)
    context = person.payment_instructions()
    context["gender"] = person.gender
    context["payment_date"] = payment.date
    context["payment_account"] = payment.account_number_full
    _send_email(person, template, context)


def send_person_event_notifications(event):
    """
    Pošle notifikace na základě PersonEvent.
    """
    try:
        if event.event == event.Event.SUPPORTER_BEGIN:
            send_supporter_begin_email(event.person)
        elif event.event == event.Event.MEMBERSHIP_BEGIN:
            send_membership_begin_email(event.person)
        elif event.event == event.Event.SUSPENSION_PAYMENT:
            send_suspension_payment_email(event.person)
        elif event.event == event.Event.SUSPENSION_PAYMENT_END:
            send_suspension_payment_end_email(event.person)
        elif event.event == event.Event.PAYMENT_NOTIFICATION:
            send_payment_notification_email(event.person)
        elif event.event == event.Event.PAYMENT_REMINDER:
            send_payment_reminder_email(event.person)
    except EmailTemplate.DoesNotExist:
        logger.error("Missing email template.", exc_info=True)


def send_username_changed_email(person, old_username):
    template = EmailTemplate.objects.get(type=EmailTemplate.Type.USERNAME_CHANGED)
    context = {
        "gender": person.gender,
        "old_username": old_username,
        "username": person.username,
    }
    _send_email(person, template, context)
