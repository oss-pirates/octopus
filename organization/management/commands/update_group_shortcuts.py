from django.core.management.base import BaseCommand

from ...models import Group


class Command(BaseCommand):
    help = "Aktualizuje zkratky skupin"

    def handle(self, *args, **options):
        self.stdout.write("Aktualizuji zkratky skupin...")

        for group in Group.objects.all().select_related("team"):
            shortcut = Group.make_shortcut(group.config, group.team)
            if shortcut != group.shortcut:
                self.stdout.write(f" + {group.shortcut} > {shortcut}")
                group.shortcut = shortcut
                group.save()
