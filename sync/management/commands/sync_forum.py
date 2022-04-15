from django.core.management.base import BaseCommand

from organization.models import Group

from ...forumdb import ForumDB
from ...process import clean_new_memebrs_group, sync_group_to_forum
from ...utils import Timer


class Command(BaseCommand):
    help = "Synchronizace Fóra"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry", action="store_true", help="Dry run without modyfying data."
        )

    def handle(self, *args, **options):
        tim = Timer(self.stdout.write)
        forum = ForumDB()

        self.stdout.write("Sync skupin do fóra...")
        for group in Group.objects.filter(sync_to_forum=True).exclude(forum_id=None):
            sync_group_to_forum(
                forum, group, dry_run=options["dry"], printer=self.stdout.write
            )

        clean_new_memebrs_group(
            forum, dry_run=options["dry"], printer=self.stdout.write
        )

        tim.print_elapsed()
