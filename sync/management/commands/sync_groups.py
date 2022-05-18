from django.core.management.base import BaseCommand

from ...forumdb import ForumDB
from ...process import sync_group_members_from_forum, sync_groups_from_forum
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

        self.stdout.write("Sync skupin z fóra do Chobotnice...")
        sync_groups_from_forum(forum, dry_run=dry_run, printer=self.stdout.write)

        self.stdout.write("Sync členů skupin z fóra do Chobotnice...")
        sync_group_members_from_forum(forum, dry_run=dry_run, printer=self.stdout.write)

        # TODO sync do fóra
        # TODO sync do mraku
        # TODO sync do LDAP

        tim.print_elapsed()
