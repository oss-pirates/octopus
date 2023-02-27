import logging
from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand
from django.template.loader import render_to_string

from notifications.models import EmailTemplate, Notification
from organization.models import Team
from people.models import Person

from ...process import people_with_overdue_payment

logger = logging.getLogger()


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
        is_html=template.format
        in [EmailTemplate.Format.HTML, EmailTemplate.Format.MARKDOWN],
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
    recipients = list(koks_team.members_emails()) + [settings.DEFAULT_FROM_EMAIL]

    return Notification.objects.create(
        type=Notification.Type.EMAIL,
        is_html=template.format
        in [EmailTemplate.Format.HTML, EmailTemplate.Format.MARKDOWN],
        subject=template.subject,
        body=body,
        hidden_recipient=",".join(recipients),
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
    recipients = list(pos_team.members_emails()) + [settings.DEFAULT_FROM_EMAIL]

    return Notification.objects.create(
        type=Notification.Type.EMAIL,
        is_html=template.format
        in [EmailTemplate.Format.HTML, EmailTemplate.Format.MARKDOWN],
        subject=template.subject,
        body=body,
        hidden_recipient=",".join(recipients),
        mark=mark,
        team=pos_team,
    )


class Command(BaseCommand):
    help = "Odešle emaily s upozorněním na členy s příspěvkem po splatnosti"

    def handle(self, *args, **options):
        self.stdout.write("Odeslání upozornění na členy s příspěvkem po splatnosti...")
        emails = []

        today = date.today()
        year, week, weekday = today.isocalendar()

        # pro AO
        if weekday in settings.PAYMENT_EMAIL_AO_WEEKDAYS:
            mark = f"overdue_payments_ao_y-{year}_w-{week}_d-{weekday}"
            if not Notification.objects.filter(mark=mark).exists():
                emails.append(create_summary_email_to_ao(mark))

        # pro KoKs
        if weekday in settings.PAYMENT_EMAIL_KOKS_WEEKDAYS:
            all_people = people_with_overdue_payment()

            for team in {p.region for p in all_people if p.region}:
                mark = f"overdue_payments_koks_team-{team.id}_y-{year}_w-{week}_d-{weekday}"
                if not Notification.objects.filter(mark=mark).exists():
                    people = [p for p in all_people if p.region == team]
                    emails.append(create_summary_email_to_koks(mark, people, team))

        # pro PKS a PMS
        if weekday in settings.PAYMENT_EMAIL_POS_WEEKDAYS:
            all_people = people_with_overdue_payment()

            for team in {p.region for p in all_people if p.region}:
                mark = (
                    f"overdue_payments_pos_team-{team.id}_y-{year}_w-{week}_d-{weekday}"
                )
                if not Notification.objects.filter(mark=mark).exists():
                    people = [p for p in all_people if p.region == team]
                    emails.append(create_summary_email_to_pos(mark, people, team))

            for team in {p.district for p in all_people if p.district}:
                mark = (
                    f"overdue_payments_pos_team-{team.id}_y-{year}_w-{week}_d-{weekday}"
                )
                if not Notification.objects.filter(mark=mark).exists():
                    people = [p for p in all_people if p.district == team]
                    emails.append(create_summary_email_to_pos(mark, people, team))

        for email in emails:
            try:
                self.stdout.write(f" + {email.mark} to {email.recipient}")
                email.send()
            except Exception:
                logger.error("Payments summary email send failed.", exc_info=True)
