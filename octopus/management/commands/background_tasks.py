from django.conf import settings
from django.core.management.base import BaseCommand

from emails.automation import create_email_accounts_for_pms
from notifications.process import resend_notifications
from people.process import (
    cleanup_expired_email_change_requests,
    resend_email_change_requests,
)
from sync.connections import roundcube_db
from sync.roundcube import sync_global_contacts
from sync.utils import Timer


class Command(BaseCommand):
    help = "Zpracovává různé úlohy na pozadí"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry", action="store_true", help="Dry run without modyfying data."
        )

    def handle(self, *args, **options):
        dry_run = options["dry"]
        tim = Timer(self.stdout.write)

        self.stdout.write("Odesílání notifikací...")
        resend_notifications()
        tim.print_elapsed()

        self.stdout.write("Úklid expirovaných žádostí o změnu emailu...")
        cleanup_expired_email_change_requests()
        tim.print_elapsed()

        self.stdout.write("Odesílání emailů na potvrzení změny emailu...")
        resend_email_change_requests()
        tim.print_elapsed()

        self.stdout.write("Vytváření emailových účtů pro PMS...")
        create_email_accounts_for_pms()
        tim.print_elapsed()

        if settings.ROUNDCUBE_DB_DSN:
            self.stdout.write("Synchronizace GAL do Roundcube...")
            sync_global_contacts(
                roundcube_db, dry_run=dry_run, printer=self.stdout.write
            )
            tim.print_elapsed()

        self.stdout.write("\nDone!")
        tim.print_elapsed()
