from django.core.management.base import BaseCommand

from ...forumdb import ForumDB
from ...utils import Timer

MAIN_SUPPORTERS_GROUP = 74


class Command(BaseCommand):
    help = "Synchronizace Fóra"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry", action="store_true", help="Dry run without modyfying data."
        )

    def handle(self, *args, **options):
        tim = Timer(self.stdout.write)
        forum = ForumDB()

        self.stdout.write("Sync RegP skupin se skupinou Registrovaní příznivci...")
        supporters = set(forum.select_supporters())
        main_supporters = set(forum.select_group_members(MAIN_SUPPORTERS_GROUP))

        for user_id in supporters - main_supporters:
            if not options["dry"]:
                forum.insert_user_group(user_id, MAIN_SUPPORTERS_GROUP)
            self.stdout.write(f" + {user_id}")

        for user_id in main_supporters - supporters:
            if not options["dry"]:
                forum.delete_user_group(user_id, MAIN_SUPPORTERS_GROUP)
            self.stdout.write(f" - {user_id}")

        tim.print_elapsed()
