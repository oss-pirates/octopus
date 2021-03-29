from datetime import datetime
from types import SimpleNamespace

from django.core.management.base import BaseCommand

from people.models import Person, PersonEvent
from sync.forumdb import ForumDB
from sync.keycloakdb import KeycloakDB


def get_registration_info(forum_user, key_user):
    if forum_user.user_regdate > key_user.created_timestamp:
        reg_date = datetime.fromtimestamp(key_user.created_timestamp)
        note = "datum z databáze Keycloak"
    else:
        reg_date = datetime.fromtimestamp(forum_user.user_regdate)
        note = "datum z databáze fóra"
    return (reg_date, note)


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

            # získání dat

            key_user = keycloak.get_user_by_username(username)
            if key_user is None:
                self.stderr.write(" - not found in Keycloak")
                continue
            key_user = SimpleNamespace(**key_user._mapping)

            forum_user = forum.get_user_by_username(username)
            if forum_user is None:
                self.stderr.write(" - not found in Forum")
                continue
            forum_user = SimpleNamespace(**forum_user._mapping)

            # verifikace dat

            if not key_user.email_verified:
                self.stderr.write(" - email not verified in Keycloak")
                continue

            if not ForumDB.is_email_valid(
                forum_user.user_email, forum_user.user_email_hash
            ):
                self.stderr.write(" - email doesn't match email_hash in Forum")
                continue

            # uložení do DB

            person = Person()

            person.forum_id = forum_user.user_id
            person.username = forum_user.username
            person.registration_email = forum_user.user_email

            person.keycloak_id = key_user.id
            if key_user.first_name != "Pirát":
                person.official_first_name = key_user.first_name
                person.official_last_name = key_user.last_name

            person.save()

            self.stderr.write(" + person")

            # zpracování eventů

            date_registered, note_registered = get_registration_info(
                forum_user, key_user
            )

            PersonEvent.objects.create(
                person=person,
                event=PersonEvent.REGISTRATION,
                date=date_registered,
                note=note_registered,
                is_auto=True,
            )

            self.stderr.write(" + registration event")

        self.stdout.write(self.style.SUCCESS("\nHotovo!"))
