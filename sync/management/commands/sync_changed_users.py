from django.core.management.base import BaseCommand

from ...keycloakdb import KeycloakDB
from ...process import sync_registration_emails_from_keycloak


class Command(BaseCommand):
    help = "Synchronizuje změny uživatelů z jiných systémů"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry", action="store_true", help="Dry run without modyfying data."
        )

    def handle(self, *args, **options):
        keycloak = KeycloakDB()

        self.stdout.write("Sync registračním emailů z DB Keycloaku...")
        sync_registration_emails_from_keycloak(
            keycloak, dry_run=options["dry"], printer=self.stdout.write
        )
        self.stdout.write("")
