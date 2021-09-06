import logging

from django.conf import settings
from django.core.management.base import BaseCommand
from django.template.loader import render_to_string

from notifications.models import EmailTemplate, Notification

from ...process import people_with_overdue_payment

logger = logging.getLogger()


class Command(BaseCommand):
    help = "Odešle email AO s členy s příspěvkem po splatnosti"

    def handle(self, *args, **options):
        self.stdout.write("Odeslání upozornění na členy s příspěvkem po splatnosti...")

        people = people_with_overdue_payment()
        table = render_to_string(
            "notifications/overdue_payments_table.html",
            {"people": people, "octopus_url": settings.OCTOPUS_URL},
        )

        template = EmailTemplate.objects.get(type=EmailTemplate.LATE_PAYMENTS_TO_AO)
        context = {"table": table}
        body = template.render(context)

        email = Notification.objects.create(
            type=Notification.EMAIL,
            is_html=template.format == EmailTemplate.HTML,
            subject=template.subject,
            body=body,
            recipient=settings.DEFAULT_FROM_EMAIL,
            hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        )

        try:
            email.send()
        except Exception:
            logger.error("Payments summary email send failed.")
