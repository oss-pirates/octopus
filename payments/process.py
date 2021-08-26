import logging
from datetime import date, timedelta

from django.conf import settings
from django.utils.timezone import now

from notifications.models import EmailTemplate, Notification
from people.models import Person, PersonEvent

logger = logging.getLogger()


def people_to_be_notified():
    today = now()
    past = today - timedelta(days=settings.PAYMENT_NOTIFICATION_DAYS)
    future = today + timedelta(days=settings.PAYMENT_NOTIFICATION_DAYS)

    notified = PersonEvent.objects.filter(
        event=PersonEvent.PAYMENT_NOTIFICATION, date__gte=past, date__lte=today
    ).values_list("person_id", flat=True)

    return (
        Person.objects.members_like()
        .filter(next_payment__gte=today, next_payment__lte=future)
        .exclude(id__in=notified)
    )


def process_payment_notification(person):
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
    )

    PersonEvent.objects.create(
        person=person,
        event=PersonEvent.PAYMENT_NOTIFICATION,
        date=date.today(),
        is_auto=True,
    )

    try:
        email.send()
    except Exception:
        logger.error("Payment notification email send failed.")
