import logging
from datetime import date, timedelta

from django.conf import settings
from django.db.models import F
from django.template.loader import render_to_string
from django.utils.timezone import now

from notifications.models import EmailTemplate, Notification
from organization.models import Team
from people.models import Person, PersonEvent

logger = logging.getLogger()


def people_to_be_notified():
    today = now()
    past = today - timedelta(days=settings.PAYMENT_NOTIFICATION_DAYS)
    future = today + timedelta(days=settings.PAYMENT_NOTIFICATION_DAYS)

    notified = PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_NOTIFICATION, date__gte=past
    ).values_list("person_id", flat=True)

    return (
        Person.objects.members_like()
        .filter(next_payment__gte=today, next_payment__lte=future)
        .exclude(id__in=notified)
    )


def people_to_be_reminded():
    past = now() - timedelta(days=settings.PAYMENT_REMINDER_DAYS)

    reminded = PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_REMINDER, date__gte=F("person__next_payment")
    ).values_list("person_id", flat=True)

    return (
        Person.objects.members_like()
        .filter(next_payment__lte=past)
        .exclude(id__in=reminded)
    )


def process_payment_notification(person):
    PersonEvent.objects.create(
        person=person,
        event=PersonEvent.Event.PAYMENT_NOTIFICATION,
        date=date.today(),
        is_auto=True,
    )


def process_payment_reminder(person):
    PersonEvent.objects.create(
        person=person,
        event=PersonEvent.Event.PAYMENT_REMINDER,
        date=date.today(),
        is_auto=True,
    )


def people_with_overdue_payment():
    past = now() - timedelta(days=settings.PAYMENT_OVERDUE_DAYS)
    people = (
        Person.objects.members_like()
        .filter(next_payment__lte=past)
        .order_by("-next_payment")
    )

    for person in people:
        notification = person.personevent_set.filter(
            event=PersonEvent.Event.PAYMENT_NOTIFICATION
        ).first()
        person.payment_notification_date = notification.date if notification else None

        reminder = person.personevent_set.filter(
            event=PersonEvent.Event.PAYMENT_REMINDER
        ).first()
        person.payment_reminder_date = reminder.date if reminder else None

    return people


def people_to_be_suspended():
    past = now() - timedelta(days=settings.PAYMENT_SUSPENSION_DAYS)
    return Person.objects.members().filter(next_payment__lte=past)


def process_suspension(person):
    PersonEvent.objects.create(
        person=person,
        event=PersonEvent.Event.SUSPENSION_PAYMENT,
        date=date.today(),
        is_auto=True,
    )


def split_suspended(people):
    suspended = [p for p in people if p.status == Person.Status.SUSPENDED_MEMBER]
    overdue = [p for p in people if p.status != Person.Status.SUSPENDED_MEMBER]
    return (overdue, suspended)


def render_table(people):
    if people:
        return render_to_string(
            "notifications/overdue_payments_table.html",
            {"people": people, "octopus_url": settings.OCTOPUS_URL},
        )
    return ""


def create_summary_email_to_ao(mark):
    overdue, suspended = split_suspended(people_with_overdue_payment())
    template = EmailTemplate.objects.get(type=EmailTemplate.Type.OVERDUE_PAYMENTS_TO_AO)
    context = {
        "overdue_table": render_table(overdue),
        "suspended_table": render_table(suspended),
    }
    body = template.render(context)

    return Notification.objects.create(
        type=Notification.Type.EMAIL,
        subject=template.subject,
        body=body,
        recipient=settings.DEFAULT_FROM_EMAIL,
        mark=mark,
        team=Team.objects.get(shortcut="AO"),
    )


def create_summary_email_to_koks(mark, people, team):
    overdue, suspended = split_suspended(people)
    template = EmailTemplate.objects.get(
        type=EmailTemplate.Type.OVERDUE_PAYMENTS_TO_KOKS
    )
    context = {
        "overdue_table": render_table(overdue),
        "suspended_table": render_table(suspended),
    }
    body = template.render(context)

    koks_team = Team.objects.get(type=Team.Type.KOKS, region=team)

    return Notification.objects.create(
        type=Notification.Type.EMAIL,
        subject=template.subject,
        body=body,
        hidden_recipient=",".join(koks_team.members_emails()),
        mark=mark,
        team=koks_team,
    )


def create_summary_email_to_pos(mark, people, team):
    overdue, suspended = split_suspended(people)
    template = EmailTemplate.objects.get(
        type=EmailTemplate.Type.OVERDUE_PAYMENTS_TO_POS
    )
    context = {
        "overdue_table": render_table(overdue),
        "suspended_table": render_table(suspended),
    }
    body = template.render(context)

    if team.type == Team.Type.KS:
        pos_team = Team.objects.get(type=Team.Type.PKS, region=team)
    else:
        pos_team = Team.objects.get(type=Team.Type.PMS, district=team)

    return Notification.objects.create(
        type=Notification.Type.EMAIL,
        subject=template.subject,
        body=body,
        hidden_recipient=",".join(pos_team.members_emails()),
        mark=mark,
        team=pos_team,
    )
