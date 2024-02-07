from django.core.management.base import BaseCommand, CommandError

from organization.models import Group
from people.models import Person


class Command(BaseCommand):
    help = "Vygeneruje CSV pro import respondentů do Limesurvey"

    def add_arguments(self, parser):
        parser.add_argument("group_shortcut", nargs="+")

    def handle(self, *args, **options):
        groups = []
        for shortcut in options["group_shortcut"]:
            try:
                groups.append(Group.objects.get(shortcut__iexact=shortcut))
            except Group.DoesNotExist:
                raise CommandError(f"Skupina se zkratkou '{shortcut}' neexistuje.")

        self.stdout.write("email,firstname,lastname")
        for p in Person.objects.filter(group_membership__group__in=groups).distinct():
            self.stdout.write(
                f'"{p.first_available_email}","{p.first_name}","{p.last_name}"'
            )
