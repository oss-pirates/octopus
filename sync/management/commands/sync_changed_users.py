from django.core.management.base import BaseCommand

from ...codimd import sync_user_ids_from_codimd
from ...connections import codimd_db, forum_db, keycloak_api, keycloak_db, mailtrain_db
from ...mailtrain import sync_user_ids_from_mailtrain
from ...process import (
    finish_registration_by_keycloak,
    fix_wrong_usernames,
    sync_names_to_keycloak,
    sync_registration_emails_from_keycloak,
    sync_registration_emails_to_forum,
)
from ...utils import Timer


class Command(BaseCommand):
    help = "Synchronizuje změny uživatelů z jiných systémů"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry", action="store_true", help="Dry run without modyfying data."
        )

    def handle(self, *args, **options):
        tim = Timer(self.stdout.write)

        self.stdout.write("Dokončení registračí z Keycloaku...")
        finish_registration_by_keycloak(
            keycloak_db, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("Sync registračních emailů z DB Keycloaku...")
        sync_registration_emails_from_keycloak(
            keycloak_db, keycloak_api, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("Sync registračních emailů do Fóra...")
        sync_registration_emails_to_forum(
            forum_db, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("Sync jmen do Keycloaku...")
        sync_names_to_keycloak(
            keycloak_api, keycloak_db, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("Fix chybných username...")
        fix_wrong_usernames(
            keycloak_api, forum_db, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("Sync ID z CodiMD...")
        sync_user_ids_from_codimd(
            codimd_db, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("Sync ID z Mailtrain...")
        sync_user_ids_from_mailtrain(
            mailtrain_db, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()
