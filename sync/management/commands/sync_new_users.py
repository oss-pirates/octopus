import logging

from django.core.management.base import BaseCommand

from ...forumdb import ForumDB
from ...keycloakapi import KeycloakAPI
from ...keycloakdb import KeycloakDB
from ...ldapdb import LdapDB
from ...process import import_person, is_email_banned, is_valid_username
from ...utils import Timer

logger = logging.getLogger()


class Command(BaseCommand):
    help = "Synchronizuje nově registrované uživatele do chobotnice a fóra"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry", action="store_true", help="Dry run without modyfying data."
        )

    def handle(self, *args, **options):
        tim = Timer(self.stdout.write)
        keydb = KeycloakDB()
        keyapi = KeycloakAPI()
        forum = ForumDB()
        ldapdb = LdapDB()

        self.stdout.write("Sync nových uživatelů z Keycloaku do Chobotnice a Fóra...")

        key_users = keydb.select_verified_users_without_forum_id()
        used_usernames = forum.select_all_clean_usernames()

        new_users = 0
        failed = 0
        invalid_username = 0
        username_taken = 0
        banned_email = 0
        missing_forum_id = 0
        missing_password = 0

        for user in key_users:

            if not is_valid_username(user.username):
                invalid_username += 1
                continue

            if is_email_banned(user.email):
                self.stdout.write(f" - banned email: {user.email}")
                banned_email += 1
                continue

            if user.username in used_usernames:
                forum_user = forum.select_user_by_username(user.username)
                if forum_user and user.email == forum_user.user_email:
                    self.stdout.write(f" - missing forum id: {user.username}")
                    missing_forum_id += 1
                else:
                    self.stdout.write(f" - username taken: {user.username}")
                    username_taken += 1
                    continue

            ldap_user = ldapdb.find_user_by_username(user.username)

            password = ldapdb.get_password(ldap_user)
            if password is None:
                missing_password += 1
                continue

            forum_id = ldapdb.get_forum_id(ldap_user)
            if forum_id is not None:
                logger.error(
                    "Missing Forum ID '%s' in Keycloak for user '%s'", forum_id, user.id
                )
                continue

            try:
                if not options["dry"]:
                    person = import_person(keydb, keyapi, forum, ldapdb, user.id)
                    if person:
                        self.stdout.write(f" + imported: {person}")
                        new_users += 1
                    else:
                        self.stdout.write(f" - import failed: {user.id}")
                        failed += 1
            except:
                logger.error("New user import failed for %s", user.id, exc_info=True)
                self.stdout.write(f" - import failed: {user.id}")
                failed += 1
                continue

        self.stdout.write("\nstats\n")
        self.stdout.write(f" + new users:         {new_users:4d}")
        self.stdout.write(f" - missing forum id:  {missing_forum_id:4d}")
        self.stdout.write(f" - invalid username:  {invalid_username:4d}")
        self.stdout.write(f" - missing password:  {missing_password:4d}")
        self.stdout.write(f" - username taken:    {username_taken:4d}")
        self.stdout.write(f" - banned email:      {banned_email:4d}")
        self.stdout.write(f" - failed imports:    {failed:4d}")

        tim.print_elapsed()
