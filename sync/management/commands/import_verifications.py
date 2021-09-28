from django.core.management.base import BaseCommand

from people.models import Person, PersonEvent

from ...forumdb import ForumDB
from ...imports import import_person
from ...keycloakdb import KeycloakDB
from ...lidedb import LideDB


def print_info(verified):
    return f"lide ID {verified.id} | {verified.pir_id} | {verified.ssoUid}"


class Command(BaseCommand):
    help = "Naimportuje do databáze stav ověření totožnosti z lidé."

    def handle(self, *args, **options):
        keycloak = KeycloakDB()
        lide = LideDB()
        forum = ForumDB()

        results = {"missing_in_keycloak": []}
        approvers_cache = {}

        for verified in lide.get_verified_people():
            self.stdout.write(f"processing: {print_info(verified)}")

            # získání dat

            try:
                person = Person.objects.get(keycloak_id=verified.ssoUid)
            except Person.DoesNotExist:
                # self.stderr.write(
                #     f" - missing person with Keycloak ID {verified.ssoUid}"
                # )

                # key_user = keycloak.select_user_by_id(verified.ssoUid)
                # if key_user is None:
                #     self.stderr.write(f" - missing ID {verified.ssoUid} in Keycloak!")
                #     results["missing_in_keycloak"].append(verified)
                #     continue

                person = import_person(keycloak, forum, sso_id=verified.ssoUid)
                if not person:
                    self.stderr.write(
                        f" - missing person with Keycloak ID {verified.ssoUid}"
                    )
                    continue
                else:
                    self.stdout.write(" + imported missing person")

            # fix jména a příjmení

            changed = False

            if person.official_first_name != verified.first_name:
                self.stdout.write(
                    f" * fix official_first_name {person.official_first_name} -> {verified.first_name}"
                )
                person.official_first_name = verified.first_name
                changed = True

            if person.official_last_name != verified.last_name:
                self.stdout.write(
                    f" * fix official_last_name {person.official_last_name} -> {verified.last_name}"
                )
                person.official_last_name = verified.last_name
                changed = True

            if changed:
                person.save()

            # konec fix jména a příjmení

            if person.is_verified:
                self.stdout.write(" . already verified, skipping")
                continue

            key_user = keycloak.select_user_by_id(verified.ssoUid)
            if key_user is None:
                self.stderr.write(f" - missing ID {verified.ssoUid} in Keycloak!")
                results["missing_in_keycloak"].append(verified)
                continue

            approver_id = verified.ident_hash_appr_by_id
            if approver_id not in approvers_cache:
                approvers_cache[approver_id] = lide.get_appuser_by_id(approver_id)
            approver = approvers_cache[approver_id]

            # vytvoření událostí

            PersonEvent.objects.create(
                person=person,
                date=verified.ident_hash_stamp,
                event=PersonEvent.VERIFICATION_DONE,
                is_auto=True,
                note=f"import z databáze lidé | ověřil*a: {approver.username}",
            )
            self.stdout.write(" + event created")

        self.stdout.write("\n------------------------------\n\n")
        self.stdout.write(f"missing in keycloak:\n\n")
        for verified in results["missing_in_keycloak"]:
            self.stdout.write(print_info(verified))

        self.stdout.write(self.style.SUCCESS("\n\nHotovo!"))
