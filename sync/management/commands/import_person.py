from django.core.management.base import BaseCommand

from people.models import Person

from ...forumdb import ForumDB
from ...imports import import_person_new
from ...keycloakapi import KeycloakAPI
from ...keycloakdb import KeycloakDB
from ...ldapdb import LdapDB


class Command(BaseCommand):
    help = "Naimportuje do databáze uživatele z Keycloaku a fóra."

    def add_arguments(self, parser):
        parser.add_argument("keycloak_id", nargs="+")

    def handle(self, *args, **options):
        keydb = KeycloakDB()
        keyapi = KeycloakAPI()
        forum = ForumDB()
        ldapdb = LdapDB()

        for keycloak_id in options["keycloak_id"]:
            self.stdout.write(f"\nprocesing: {keycloak_id}")

            try:
                person = Person.objects.get(keycloak_id=keycloak_id)
                self.stdout.write(f" . already exists: {person}")
                continue
            except Person.DoesNotExist:
                pass

            person = import_person_new(keydb, keyapi, forum, ldapdb, keycloak_id)
            if person:
                self.stdout.write(" + imported")
                person.system_tags.add("manual import")
            else:
                self.stdout.write(" - import failed")

        self.stdout.write(self.style.SUCCESS("\nHotovo!"))
