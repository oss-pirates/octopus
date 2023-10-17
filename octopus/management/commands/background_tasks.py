from django.core.management.base import BaseCommand

from emails.automation import create_email_accounts_for_pms
from notifications.process import resend_notifications
from people.process import (
    cleanup_expired_email_change_requests,
    resend_email_change_requests,
)


class Command(BaseCommand):
    help = "Zpracovává různé úlohy na pozadí"

    def handle(self, *args, **options):
        self.stdout.write("Odesílání notifikací...")
        resend_notifications()

        self.stdout.write("Úklid expirovaných žádostí o změnu emailu...")
        cleanup_expired_email_change_requests()

        self.stdout.write("Odesílání emailů na potvrzení změny emailu...")
        resend_email_change_requests()

        self.stdout.write("Vytváření emailových účtů pro PMS...")
        create_email_accounts_for_pms()
