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


def send_membership_begin_email(person):
    template = EmailTemplate.objects.get(type=EmailTemplate.MEMBERSHIP_BEGIN)
    context = {"gender": person.gender}
    body = template.render(context)

    email = Notification.objects.create(
        type=Notification.EMAIL,
        is_html=template.format == EmailTemplate.HTML,
        subject=template.subject,
        body=body,
        recipient=person.registration_email,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        person=person,
    )

    try:
        email.send()
    except Exception:
        logger.error("Membership begin email send failed.", exc_info=True)


def send_supporter_begin_email(person):
    template = EmailTemplate.objects.get(type=EmailTemplate.SUPPORTER_BEGIN)
    context = {"gender": person.gender}
    body = template.render(context)

    email = Notification.objects.create(
        type=Notification.EMAIL,
        is_html=template.format == EmailTemplate.HTML,
        subject=template.subject,
        body=body,
        recipient=person.registration_email,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        person=person,
    )

    try:
        email.send()
    except Exception:
        logger.error("Supporter begin email send failed.", exc_info=True)


def send_suspension_payment_email(person):
    template = EmailTemplate.objects.get(type=EmailTemplate.MEMBERSHIP_SUSPENSION)
    context = person.payment_instructions()
    context["gender"] = person.gender
    context["deadline"] = person.next_payment + timedelta(
        days=settings.PAYMENT_SUSPENSION_DAYS
    )
    body = template.render(context)

    email = Notification.objects.create(
        type=Notification.EMAIL,
        is_html=template.format == EmailTemplate.HTML,
        subject=template.subject,
        body=body,
        recipient=person.registration_email,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        person=person,
    )

    try:
        email.send()
    except Exception:
        logger.error("Membership suspension email send failed.", exc_info=True)


def send_suspension_payment_end_email(person):
    template = EmailTemplate.objects.get(type=EmailTemplate.MEMBERSHIP_SUSPENSION_END)
    context = person.payment_instructions()
    context["gender"] = person.gender
    body = template.render(context)

    email = Notification.objects.create(
        type=Notification.EMAIL,
        is_html=template.format == EmailTemplate.HTML,
        subject=template.subject,
        body=body,
        recipient=person.registration_email,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        person=person,
    )

    try:
        email.send()
    except Exception:
        logger.error("Membership suspension end email send failed.", exc_info=True)


def send_payment_notification_email(person):
    template = EmailTemplate.objects.get(type=EmailTemplate.PAYMENT_NOTIFICATION)
    context = person.payment_instructions()
    context["gender"] = person.gender
    body = template.render(context)

    email = Notification.objects.create(
        type=Notification.EMAIL,
        is_html=template.format == EmailTemplate.HTML,
        subject=template.subject,
        body=body,
        recipient=person.registration_email,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        person=person,
    )

    try:
        email.send()
    except Exception:
        logger.error("Payment notification email send failed.", exc_info=True)


def send_payment_reminder_email(person):
    template = EmailTemplate.objects.get(type=EmailTemplate.PAYMENT_REMINDER)
    context = person.payment_instructions()
    context["gender"] = person.gender
    context["deadline"] = person.next_payment + timedelta(
        days=settings.PAYMENT_SUSPENSION_DAYS
    )
    body = template.render(context)

    email = Notification.objects.create(
        type=Notification.EMAIL,
        is_html=template.format == EmailTemplate.HTML,
        subject=template.subject,
        body=body,
        recipient=person.registration_email,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        person=person,
    )

    try:
        email.send()
    except Exception:
        logger.error("Payment reminder email send failed.", exc_info=True)


def send_person_event_notifications(event):
    """
    Pošle notifikace na základě PersonEvent.
    """
    if event.event == event.SUPPORTER_BEGIN:
        send_supporter_begin_email(event.person)
    elif event.event == event.MEMBERSHIP_BEGIN:
        send_membership_begin_email(event.person)
    elif event.event == event.SUSPENSION_PAYMENT:
        send_suspension_payment_email(event.person)
    elif event.event == event.SUSPENSION_PAYMENT_END:
        send_suspension_payment_end_email(event.person)
    elif event.event == event.PAYMENT_NOTIFICATION:
        send_payment_notification_email(event.person)
    elif event.event == event.PAYMENT_REMINDER:
        send_payment_reminder_email(event.person)
