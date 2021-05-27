from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from applications.models import SupporterApplication, VerificationApplication
from organization.models import Team
from people.models import Person, PersonEvent

from ...forumdb import ForumDB
from ...imports import import_person
from ...keycloakdb import KeycloakDB
from ...lidedb import LideDB


def print_info(old):
    return f"lide ID {old.id} | {old.pir_id} | {old.ssoUid}"


class Command(BaseCommand):
    help = (
        "Naimportuje do databáze žádosti ověření totožnosti z Lidé novější než 1.1.2021"
    )

    def handle(self, *args, **options):
        keycloak = KeycloakDB()
        lide = LideDB()
        forum = ForumDB()

        import_user = get_user_model().objects.get(person__username="import")

        institutions = lide.get_all_institutions()

        for old in lide.get_people_with_recent_application():
            self.stdout.write(f"processing: {print_info(old)}")

            try:
                person = Person.objects.get(keycloak_id=old.ssoUid)
            except Person.DoesNotExist:
                person = import_person(keycloak, forum, sso_id=old.ssoUid)
                if not person:
                    self.stderr.write(
                        f" - missing person with Keycloak ID {old.ssoUid}"
                    )
                    continue
                else:
                    self.stdout.write(" + imported missing person")

            if person.is_verified:
                self.stdout.write(" . skip already verified")
                continue

            if person.verificationapplication_set.exists():
                self.stdout.write(" . skip already has verification application")
                continue

            if not person.home_team:
                inst = next(i for i in institutions if i.id == old.memberOf_id)
                team = Team.objects.get(people_db_id=inst.code_num)
                person.home_team = team
                person._change_reason = "import domácího sdružení dle databáze lidé"
                person.save()
                print(f" * found team {team}")

            # vytvoření žádosti ověření totožnosti

            ver_app = VerificationApplication.create(
                person, import_user, "import z databáze lidé"
            )
            ver_app.created_at = old.ident_hash_stamp
            ver_app.save()

            event = person.personevent_set.get(
                event=PersonEvent.VERIFICATION_APPLIED, set_by=import_user
            )
            event.date = ver_app.created_at.date()
            event.save()

            self.stdout.write(" + created verification application")

            # vytvoření žádosti stát se RegP
            if person.status == Person.PERSON:
                sup_app = SupporterApplication.create(
                    person, import_user, "import z databáze lidé"
                )
                sup_app.created_at = old.ident_hash_stamp
                sup_app.save()

                event = person.personevent_set.get(
                    event=PersonEvent.SUPPORTER_APPLIED, set_by=import_user
                )
                event.date = sup_app.created_at.date()
                event.save()

                self.stdout.write(" + created supporter application")
