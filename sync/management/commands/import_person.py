from django.core.management.base import BaseCommand

from people.models import Person

from ...forumdb import ForumDB
from ...imports import import_person
from ...keycloakdb import KeycloakDB


class Command(BaseCommand):
    help = "Naimportuje do databáze uživatele z Keycloaku a fóra."

    def add_arguments(self, parser):
        parser.add_argument("username", nargs="+")

    def handle(self, *args, **options):
        keycloak = KeycloakDB()
        forum = ForumDB()

        for username in options["username"]:
            self.stdout.write(f"\nprocesing: {username}")
            username = username.lower()

            if Person.objects.filter(username_clean=username).exists():
                self.stdout.write(" . already exists")
                continue

            person = import_person(keycloak, forum, username=username)
            if person:
                self.stdout.write(" + imported")
                person.system_tags.add("manual import")
            else:
                self.stdout.write(" - import failed")

        self.stdout.write(self.style.SUCCESS("\nHotovo!"))
