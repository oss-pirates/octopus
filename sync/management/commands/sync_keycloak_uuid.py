import logging

from django.core.management.base import BaseCommand

from ...keycloakdb import KeycloakDB
from ...ldapdb import LdapDB
from ...utils import Timer

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Synchronizuje UUID z Keycloaku do LDAP"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry", action="store_true", help="Dry run without modyfying data."
        )

    def handle(self, *args, **options):
        tim = Timer(self.stdout.write)
        keydb = KeycloakDB()
        ldapdb = LdapDB()

        self.stdout.write("Sync UUID z Keycloaku do LDAP...")

        ldap_users = ldapdb.find_users_without_keycloak_uuid()

        for user in ldap_users:
            username = ldapdb.get_username(user)
            key_user = keydb.select_user_by_username(username)

            if not key_user:
                logger.error(
                    "Missing user '%s' in Keycloak DB", username, exc_info=True
                )
                continue

            self.stdout.write(
                f" + saving Keycloak UUID '{key_user.id}' for '{username}'"
            )
            if not options["dry"]:
                ldapdb.modify_user_keycloak_uuid(user, key_user.id)

        tim.print_elapsed()
