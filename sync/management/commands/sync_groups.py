from django.core.management.base import BaseCommand

from organization.models import Group

from ...forumdb import ForumDB
from ...nextclouddb import NextcloudDB
from ...process import (
    clean_new_memebrs_group,
    sync_group_members_from_forum,
    sync_group_members_to_nextcloud,
    sync_group_to_forum,
    sync_groups_from_forum,
    sync_groups_to_nextcloud,
)
from ...utils import Timer


class Command(BaseCommand):
    help = "Synchronizace skupin"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry", action="store_true", help="Dry run without modyfying data."
        )

    def handle(self, *args, **options):
        dry_run = options["dry"]
        tim = Timer(self.stdout.write)
        forum = ForumDB()
        nextcloud = NextcloudDB()

        # self.stdout.write("\nSync skupin z fóra do Chobotnice...")
        # sync_groups_from_forum(forum, dry_run=dry_run, printer=self.stdout.write)

        # self.stdout.write("\nSync členů skupin z fóra do Chobotnice...")
        # sync_group_members_from_forum(forum, dry_run=dry_run, printer=self.stdout.write)

        # self.stdout.write("\nSync členů skupin do fóra...")
        # for group in Group.objects.filter(sync_to_forum=True).exclude(forum_id=None):
        #     sync_group_to_forum(
        #         forum, group, dry_run=dry_run, printer=self.stdout.write
        #     )
        # clean_new_memebrs_group(forum, dry_run=dry_run, printer=self.stdout.write)

        self.stdout.write("\nSync skupin do Nextcloudu...")
        sync_groups_to_nextcloud(nextcloud, dry_run=dry_run, printer=self.stdout.write)
        sync_group_members_to_nextcloud(
            nextcloud, dry_run=dry_run, printer=self.stdout.write
        )

        # TODO sync do mraku
        # TODO sync do LDAP

        tim.print_elapsed()
