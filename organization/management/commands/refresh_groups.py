from django.core.management.base import BaseCommand

from ...models import Group, TeamMembership


class Command(BaseCommand):
    help = "Aktualizuje seznam skupin a členství ve skupinách"

    def handle(self, *args, **options):
        self.stdout.write("Aktualizuji stávající skupiny...")

        for group in Group.objects.all():
            group.update_auto_memberships()
            self.stdout.write(f" . {group}")

        self.stdout.write("\nVytvářím nové skupiny...")

        created_groups = []

        tms = (
            TeamMembership.objects.active()
            .filter(is_suspended=False)
            .order_by("team_id", "role")
            .distinct("team_id", "role")
        )
        count = tms.count()
        for num, tm in enumerate(tms):
            self.stdout.write(f"{num+1}/{count}")
            for group, created in tm.create_auto_groups():
                if created:
                    created_groups.append(group)
                    self.stdout.write(f" + {group}")
                else:
                    self.stdout.write(f" . {group}")

        if created_groups:
            self.stdout.write("\nNové skupiny:")
            for group in created_groups:
                self.stdout.write(f" + {group}")
