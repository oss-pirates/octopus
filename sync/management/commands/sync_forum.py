from django.core.management.base import BaseCommand

from organization.models import Group

from ...forumdb import ForumDB
from ...process import (
    add_missing_members_to_forum_group,
    remove_orphaned_members_from_forum_group,
)
from ...utils import Timer

MAIN_SUPPORTERS_GROUP = 74

KS_PHA_MEMBERS_GROUP = 33
KS_PHA_HOSTS_GROUP = 416
KS_PHA_MEMBERS_AND_HOSTS_GROUP = 733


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
        # Nejdřív musíme všechny vyházet, aby se nastavil uživatel na default
        # skupinu, až pak nastavíme nové skupiny. Protože nová hlavní supina
        # uživatele (a rank a barva) přepisuje jen nastavení z default skupiny.
        for group in Group.objects.filter(sync_to_forum=True).exclude(forum_id=None):
            remove_orphaned_members_from_forum_group(
                forum, group, dry_run=options["dry"], printer=self.stdout.write
            )
        for group in Group.objects.filter(sync_to_forum=True).exclude(forum_id=None):
            add_missing_members_to_forum_group(
                forum, group, dry_run=options["dry"], printer=self.stdout.write
            )

        tim.print_elapsed()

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

        self.stdout.write("Sync pražských skupin členů a hostujících do jedné...")
        pha_expected = set(forum.select_group_members(KS_PHA_MEMBERS_GROUP)) | set(
            forum.select_group_members(KS_PHA_HOSTS_GROUP)
        )
        pha_actual = set(forum.select_group_members(KS_PHA_MEMBERS_AND_HOSTS_GROUP))

        for user_id in pha_expected - pha_actual:
            if not options["dry"]:
                forum.insert_user_group(user_id, KS_PHA_MEMBERS_AND_HOSTS_GROUP)
            self.stdout.write(f" + {user_id}")

        for user_id in pha_actual - pha_expected:
            if not options["dry"]:
                forum.delete_user_group(user_id, KS_PHA_MEMBERS_AND_HOSTS_GROUP)
            self.stdout.write(f" - {user_id}")

        tim.print_elapsed()
