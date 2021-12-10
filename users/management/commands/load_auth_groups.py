from django.contrib.auth.models import Group as AuthGroup
from django.contrib.auth.models import Permission
from django.core.management.base import BaseCommand

from ...config import AUTH_GROUPS


class Command(BaseCommand):
    help = "Nahraje do databáze skupiny pro oprávnění"

    def handle(self, *args, **options):
        self.stdout.write("Nahrávám skupiny pro oprávnění...")

        for config in AUTH_GROUPS.values():
            self.stdout.write(f"+ {config.name}")
            group, _ = AuthGroup.objects.get_or_create(name=config.name)
            permissions = Permission.objects.filter(codename__in=config.permissions)
            group.permissions.set(list(permissions))

        for group in AuthGroup.objects.exclude(name__in=AUTH_GROUPS.keys()):
            self.stdout.write(f"- {group.name}")
            group.delete()
