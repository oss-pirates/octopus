import logging
from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand
from django.template.loader import render_to_string

from notifications.models import EmailTemplate, Notification
from organization.models import Team

from ...process import people_with_overdue_payment

logger = logging.getLogger()


def create_summary_email_to_ao(mark):
    people = people_with_overdue_payment()
    table = render_to_string(
        "notifications/overdue_payments_table.html",
        {"people": people, "octopus_url": settings.OCTOPUS_URL},
    )

    template = EmailTemplate.objects.get(type=EmailTemplate.OVERDUE_PAYMENTS_TO_AO)
    context = {"table": table}
    body = template.render(context)

    return Notification.objects.create(
        type=Notification.EMAIL,
        is_html=template.format == EmailTemplate.HTML,
        subject=template.subject,
        body=body,
        recipient=settings.DEFAULT_FROM_EMAIL,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        mark=mark,
    )


def create_summary_email_to_koks(mark):
    people = people_with_overdue_payment()
    table = render_to_string(
        "notifications/overdue_payments_table.html",
        {"people": people, "octopus_url": settings.OCTOPUS_URL},
    )

    template = EmailTemplate.objects.get(type=EmailTemplate.OVERDUE_PAYMENTS_TO_KOKS)
    context = {"table": table}
    body = template.render(context)

    return Notification.objects.create(
        type=Notification.EMAIL,
        is_html=template.format == EmailTemplate.HTML,
        subject=template.subject,
        body=body,
        recipient=settings.PAYMENT_EMAIL_KOKS_RECIPIENT,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        mark=mark,
    )


def create_summary_email_to_pos(mark, people, team):
    table = render_to_string(
        "notifications/overdue_payments_table.html",
        {"people": people, "octopus_url": settings.OCTOPUS_URL},
    )

    template = EmailTemplate.objects.get(type=EmailTemplate.OVERDUE_PAYMENTS_TO_POS)
    context = {"table": table}
    body = template.render(context)

    if team.type == Team.KS:
        recipient = (
            Team.objects.filter(type=Team.PKS, parent__parent=team).first().group_email
        )
    else:
        recipient = (
            Team.objects.filter(type=Team.PMS, parent__parent=team).first().group_email
        )

    return Notification.objects.create(
        type=Notification.EMAIL,
        is_html=template.format == EmailTemplate.HTML,
        subject=template.subject,
        body=body,
        recipient=recipient,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        mark=mark,
    )


class Command(BaseCommand):
    help = "Odešle emaily s upozorněním na členy s příspěvkem po splatnosti"

    def handle(self, *args, **options):
        self.stdout.write("Odeslání upozornění na členy s příspěvkem po splatnosti...")
        emails = []

        today = date.today()
        _, week, weekday = today.isocalendar()

        # pro AO
        if weekday in settings.PAYMENT_EMAIL_AO_WEEKDAYS:
            mark = f"overdue_payments_ao_d-{weekday}_w-{week}"
            if not Notification.objects.filter(mark=mark).exists():
                emails.append(create_summary_email_to_ao(mark))

        # pro KoKs
        if weekday in settings.PAYMENT_EMAIL_KOKS_WEEKDAYS:
            mark = f"overdue_payments_koks_d-{weekday}_w-{week}"
            if not Notification.objects.filter(mark=mark).exists():
                emails.append(create_summary_email_to_koks(mark))

        # pro PKS a PMS
        if weekday in settings.PAYMENT_EMAIL_POS_WEEKDAYS:
            all_people = people_with_overdue_payment()

            for team in {p.region for p in all_people if p.region}:
                mark = f"overdue_payments_pos_id-{team.id}_d-{weekday}_w-{week}"
                if not Notification.objects.filter(mark=mark).exists():
                    people = [p for p in all_people if p.region == team]
                    emails.append(create_summary_email_to_pos(mark, people, team))

            for team in {p.district for p in all_people if p.district}:
                mark = f"overdue_payments_pos_id-{team.id}_d-{weekday}_w-{week}"
                if not Notification.objects.filter(mark=mark).exists():
                    people = [p for p in all_people if p.district == team]
                    emails.append(create_summary_email_to_pos(mark, people, team))

        for email in emails:
            try:
                self.stdout.write(f" + {email.mark} to {email.recipient}")
                email.send()
            except Exception:
                logger.error("Payments summary email send failed.")
