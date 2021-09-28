from collections import defaultdict

from django.core.management.base import BaseCommand

from organization.models import Team
from people.models import Person, PersonEvent

from ...forumdb import ForumDB
from ...imports import import_person
from ...keycloakdb import KeycloakDB


class Command(BaseCommand):
    help = "Naimportuje RegP dle skupin na fóru"

    def handle(self, *args, **options):
        forum = ForumDB()
        keycloak = KeycloakDB()

        errors = defaultdict(set)

        teams_ms_regp = list(
            Team.objects.filter(type=Team.MS_REGP).select_related("parent")
        )
        teams_ks_regp = list(
            Team.objects.filter(type=Team.KS_REGP).select_related("parent")
        )

        # nejdřív MS, pak KS
        for team in teams_ms_regp + teams_ks_regp:

            if team.forum_id is None:
                errors["missing_team_forum_id"].add(team)
                self.stderr.write(f"Missing Forum ID for {team}")
                continue

            user_ids = forum.select_group_members(team.forum_id)

            for user_id in user_ids:
                try:
                    person = Person.objects.get(forum_id=user_id)
                except Person.DoesNotExist:
                    forum_user = forum.select_user_by_id(user_id)

                    username = forum_user.username_clean
                    if Person.objects.filter(username_clean=username).exists():
                        errors["import_fail_username_taken"].add(username)
                        self.stderr.write(f"Username taken: {username}")
                        continue

                    person = import_person(keycloak, forum, username=username)
                    if person:
                        self.stdout.write(f" + imported {person}")
                    else:
                        keycloak_id = keycloak.select_id_by_forum_id(user_id)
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

                if person.status in [Person.SUPPORTER, Person.SUSPENDED_SUPPORTER]:
                    continue

                # nastavíme home_team

                if person.home_team is None:
                    person.home_team = team.parent
                    person._change_reason = "import domácího sdružení dle fóra"
                    person.save()
                else:
                    if team.type == Team.MS_REGP:
                        if person.home_team != team.parent:
                            errors["wrong_home_team"].add(
                                (person, person.home_team, team.parent)
                            )
                            continue

                    elif team.type == Team.KS_REGP:
                        if person.home_team != team.parent:
                            if person.region != team.parent:
                                errors["wrong_region"].add(
                                    (
                                        person,
                                        person.home_team,
                                        person.region,
                                        team.parent,
                                    )
                                )
                                continue

                # nevíme kdy člověk zažádal a byl přijat jako RegP, tak to uděláme
                # dle ověření

                verification_event = (
                    person.personevent_set.filter(event=PersonEvent.VERIFICATION_DONE)
                    .order_by("date")
                    .first()
                )

                PersonEvent.objects.create(
                    person=person,
                    date=verification_event.date,
                    event=PersonEvent.SUPPORTER_APPLIED,
                    is_auto=True,
                    note="import z databáze lidé (datum dle ověření)",
                )
                self.stdout.write(f" + supporter applied event")

                PersonEvent.objects.create(
                    person=person,
                    date=verification_event.date,
                    event=PersonEvent.SUPPORTER_ACCEPTED,
                    is_auto=True,
                    note="import z databáze lidé (datum dle ověření)",
                )
                self.stdout.write(f" + supporter accepted event")

        self.stdout.write("\n----------------\n")
        for key, values in errors.items():
            self.stdout.write(f"\n{key}\n\n")
            for val in values:
                if isinstance(val, Person):
                    self.stdout.write(f"  - {val.forum_id} | {val}")
                else:
                    self.stdout.write(f"  - {val}")
