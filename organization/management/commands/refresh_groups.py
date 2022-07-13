from django.core.management.base import BaseCommand

from ...config import AUTO_GROUP_CONFIGS
from ...models import Group, GroupConfig, TeamMembership


class Command(BaseCommand):
    help = "Aktualizuje seznam skupin a členství ve skupinách"

    def handle(self, *args, **options):
        self.stdout.write("Generuji konfigurace skupin...")
        for conf in AUTO_GROUP_CONFIGS.values():
            try:
                GroupConfig.objects.get(name=conf.key)
            except GroupConfig.DoesNotExist:
                self.stdout.write(f" + {conf.key}")

                if conf.bound_roles:
                    bound_roles_json = [mc.to_dict() for mc in conf.bound_roles]
                else:
                    bound_roles_json = None

                if conf.precondition_roles:
                    precondition_roles_json = [
                        mc.to_dict() for mc in conf.precondition_roles
                    ]
                else:
                    precondition_roles_json = None

                gc = GroupConfig.objects.create(
                    name=conf.key,
                    team_type=conf.team_type,
                    shortcut_part=conf.shortcut_part,
                    management=conf.management,
                    forum_priority=conf.forum_priority,
                    voting=conf.voting,
                    name_format=conf.name_format,
                    bound_roles_json=bound_roles_json,
                    precondition_roles_json=precondition_roles_json,
                )

                for g in Group.objects.filter(config_key=conf.key):
                    g.config = gc
                    g.save()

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
