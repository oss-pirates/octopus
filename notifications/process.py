import logging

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


def send_person_event_notifications(event):
    """
    Pošle notifikace na základě PersonEvent.
    """
    if event.event == event.SUPPORTER_BEGIN:
        send_supporter_begin_email(event.person)
    elif event.event == event.MEMBERSHIP_BEGIN:
        send_membership_begin_email(event.person)
