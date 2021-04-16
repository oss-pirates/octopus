from collections import defaultdict

from django.core.management.base import BaseCommand

from organization.models import Team
from people.models import Person

from ...forumdb import ForumDB
from ...imports import import_person
from ...keycloakdb import KeycloakDB


class Command(BaseCommand):
    help = "Naimportuje RegP dle skupin na fóru"

    def handle(self, *args, **options):
        forum = ForumDB()
        keycloak = KeycloakDB()

        errors = defaultdict(set)

        for team in Team.objects.filter(
            type__in=[Team.MS_REGP, Team.KS_REGP, Team.REGP]
        ):

            if team.forum_id is None:
                errors["missing_team_forum_id"].add(team)
                self.stderr.write(f"Missing Forum ID for {team}")
                continue

            user_ids = forum.get_group_members(team.forum_id)

            for user_id in user_ids:
                try:
                    person = Person.objects.get(forum_id=user_id)
                except Person.DoesNotExist:
                    forum_user = forum.get_user_by_id(user_id)

                    username = forum_user.username_clean
                    if Person.objects.filter(username_clean=username).exists():
                        errors["import_fail_username_taken"].add(username)
                        self.stderr.write(f"Username taken: {username}")
                        continue

                    person = import_person(keycloak, forum, username=username)
                    if person:
                        self.stdout.write(f" + imported {person}")
                    else:
                        keycloak_id = keycloak.get_id_by_forum_id(user_id)
                        if keycloak_id:
                            errors["found_missing_in_keycloak"].add(
                                (user_id, keycloak_id)
                            )
                            person = import_person(keycloak, forum, sso_id=keycloak_id)
                            if person:
                                self.stdout.write(f" + imported {person}")
                            else:
                                errors["import_fail_keycloak"].add(
                                    (user_id, keycloak_id)
                                )
                                self.stderr.write(
                                    f"Missing Person with forum ID: {user_id}"
                                )
                                continue
                        else:
                            errors["import_fail_missing_user_ids"].add(user_id)
                            self.stderr.write(
                                f"Missing Person with forum ID: {user_id}"
                            )
                            continue

                if person.status == Person.MEMBER:
                    errors["unexpected_member"].add(person)
                    self.stderr.write(
                        f"Unexpected member | {person} | forum ID: {user_id}"
                    )
                    continue

                if person.status == Person.SUSPENDED_MEMBER:
                    errors["unexpected_suspended_member"].add(person)
                    self.stderr.write(
                        f"Unexpected suspension | {person} | forum ID: {user_id}"
                    )
                    continue

                if person.status == Person.DEAD:
                    errors["unexpected_dead"].add(person)
                    self.stderr.write(
                        f"Unexpected dead | {person} | forum ID: {user_id}"
                    )
                    continue

                if not person.is_verified:
                    errors["not_verified"].add(person)
                    self.stderr.write(
                        f"Not verified | {person.get_status_display()} | {person} | forum ID: {user_id}"
                    )
                    continue

                # TODO

        self.stdout.write("\n----------------\n")
        for key, values in errors.items():
            self.stdout.write(f"\n{key}\n\n")
            for val in values:
                if isinstance(val, Person):
                    self.stdout.write(f"  - {val.forum_id} | {val}")
                else:
                    self.stdout.write(f"  - {val}")
