import logging
from datetime import date, timedelta

from django.conf import settings
from django.db.models import F
from django.utils.timezone import now

from notifications.models import EmailTemplate, Notification
from people.models import Person, PersonEvent

logger = logging.getLogger()


def people_to_be_notified():
    today = now()
    past = today - timedelta(days=settings.PAYMENT_NOTIFICATION_DAYS)
    future = today + timedelta(days=settings.PAYMENT_NOTIFICATION_DAYS)

    notified = PersonEvent.objects.filter(
        event=PersonEvent.PAYMENT_NOTIFICATION, date__gte=past
    ).values_list("person_id", flat=True)

    return (
        Person.objects.members_like()
        .filter(next_payment__gte=today, next_payment__lte=future)
        .exclude(id__in=notified)
    )


def people_to_be_reminded():
    past = now() - timedelta(days=settings.PAYMENT_REMINDER_DAYS)

    reminded = PersonEvent.objects.filter(
        event=PersonEvent.PAYMENT_REMINDER, date__gte=F("person__next_payment")
    ).values_list("person_id", flat=True)

    return (
        Person.objects.members_like()
        .filter(next_payment__lte=past)
        .exclude(id__in=reminded)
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
        person=person,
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
        logger.error("Payment notification email send failed.", exc_info=True)


def process_payment_reminder(person):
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

    PersonEvent.objects.create(
        person=person,
        event=PersonEvent.PAYMENT_REMINDER,
        date=date.today(),
        is_auto=True,
    )

    try:
        email.send()
    except Exception:
        logger.error("Payment reminder email send failed.", exc_info=True)


def people_with_overdue_payment():
    past = now() - timedelta(days=settings.PAYMENT_OVERDUE_DAYS)
    people = (
        Person.objects.members_like()
        .filter(next_payment__lte=past)
        .order_by("-next_payment")
    )

    for person in people:
        notification = person.personevent_set.filter(
            event=PersonEvent.PAYMENT_NOTIFICATION
        ).first()
        person.payment_notification_date = notification.date if notification else None

        reminder = person.personevent_set.filter(
            event=PersonEvent.PAYMENT_REMINDER
        ).first()
        person.payment_reminder_date = reminder.date if reminder else None

    return people


def people_to_be_suspended():
    past = now() - timedelta(days=settings.PAYMENT_SUSPENSION_DAYS)
    return Person.objects.members().filter(next_payment__lte=past)


def process_suspension(person):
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

    PersonEvent.objects.create(
        person=person,
        event=PersonEvent.SUSPENSION_PAYMENT,
        date=date.today(),
        is_auto=True,
    )

    try:
        email.send()
    except Exception:
        logger.error("Membership suspension email send failed.", exc_info=True)


def process_suspension_end(person):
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
