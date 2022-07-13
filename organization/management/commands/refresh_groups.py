from django.core.management.base import BaseCommand

from ...models import Group, GroupConfig, TeamMembership


class Command(BaseCommand):
    help = "Aktualizuje seznam skupin a členství ve skupinách"

    def handle(self, *args, **options):
        self.stdout.write("Aktualizuji stávající skupiny...")

        for group in Group.objects.filter(management=Group.Management.AUTO):
            group.update_auto_memberships()
            self.stdout.write(f" . {group}")

        self.stdout.write("\nVytvářím nové skupiny...")

        group_configs = GroupConfig.objects.all()
        created_groups = []

        tms = (
            TeamMembership.objects.active()
            .order_by("team_id", "role", "is_suspended")
            .distinct("team_id", "role", "is_suspended")
        )
        count = tms.count()
        for num, tm in enumerate(tms):
            self.stdout.write(f"{num+1}/{count}")
            for group, created in tm.create_auto_groups(group_configs):
                if created:
                    created_groups.append(group)
                    self.stdout.write(f" + {group}")
                else:
                    self.stdout.write(f" . {group}")

        if created_groups:
            self.stdout.write("\nNové skupiny:")
            for group in created_groups:
                self.stdout.write(f" + {group}")
