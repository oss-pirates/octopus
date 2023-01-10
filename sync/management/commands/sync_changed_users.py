from django.core.management.base import BaseCommand

from ...forumdb import ForumDB
from ...keycloakapi import KeycloakAPI
from ...keycloakdb import KeycloakDB
from ...process import (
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
        keyapi = KeycloakAPI()
        keydb = KeycloakDB()
        forum = ForumDB()

        self.stdout.write("Sync registračních emailů z DB Keycloaku...")
        sync_registration_emails_from_keycloak(
            keydb, keyapi, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("Sync registračních emailů do Fóra...")
        sync_registration_emails_to_forum(
            forum, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("Sync jmen do Keycloaku...")
        sync_names_to_keycloak(
            keyapi, keydb, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("Fix chybných username...")
        fix_wrong_usernames(
            keyapi, forum, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()
