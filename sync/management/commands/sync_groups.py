import logging

from django.core.management.base import BaseCommand

from organization.models import Group

from ...connections import forum_db, keycloak_api, keycloak_db, nextcloud_db
from ...process import (
    clean_new_memebrs_group,
    sync_group_members_from_forum,
    sync_group_members_to_keycloak,
    sync_group_members_to_nextcloud,
    sync_group_to_forum,
    sync_groups_from_forum,
    sync_groups_to_keycloak,
    sync_groups_to_nextcloud,
)
from ...utils import Timer

logger = logging.getLogger()


class Command(BaseCommand):
    help = "Synchronizace skupin"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry", action="store_true", help="Dry run without modyfying data."
        )

    def handle(self, *args, **options):
        dry_run = options["dry"]
        tim = Timer(self.stdout.write)

        # Forum

        self.stdout.write("\nSync skupin z fóra do Chobotnice...")
        sync_groups_from_forum(forum_db, dry_run=dry_run, printer=self.stdout.write)
        tim.print_elapsed()

        self.stdout.write("\nSync členů skupin z fóra do Chobotnice...")
        sync_group_members_from_forum(
            forum_db, dry_run=dry_run, printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("\nSync členů skupin do fóra...")
        for group in Group.objects.filter(sync_to_forum=True).exclude(forum_id=None):
            sync_group_to_forum(
                forum_db, group, dry_run=dry_run, printer=self.stdout.write
            )
        clean_new_memebrs_group(forum_db, dry_run=dry_run, printer=self.stdout.write)
        tim.print_elapsed()

        # Nextcloud

        self.stdout.write("\nSync skupin do Nextcloudu...")
        sync_groups_to_nextcloud(
            nextcloud_db, dry_run=dry_run, printer=self.stdout.write
        )
        sync_group_members_to_nextcloud(
            nextcloud_db, dry_run=dry_run, printer=self.stdout.write
        )
        tim.print_elapsed()

        # Keycloak

        self.stdout.write("\nSync skupin do Keycloak...")
        sync_groups_to_keycloak(
            keycloak_db, keycloak_api, dry_run=dry_run, printer=self.stdout.write
        )
        sync_group_members_to_keycloak(
            keycloak_db, keycloak_api, dry_run=dry_run, printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("\nDone!")
        tim.print_elapsed()
