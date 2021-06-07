from django.core.management.base import BaseCommand

from organization.models import Team
from people.models import Person

from ...lidedb import LideDB


class Command(BaseCommand):
    help = "Naimportuje ID objektů z DB lidé"

    def handle(self, *args, **options):
        lide = LideDB()

        # import ID oblastních sdružení

        self.stdout.write("TEAMS:")

        institutions = {}
        for institution in lide.get_all_institutions():
            institutions[institution.code_num] = institution.id

        for team in Team.objects.filter(type__in=[Team.KS, Team.MS], lide_db_id=None):
            if team.people_db_id in institutions:
                self.stdout.write(f" + found {team}")
                team.lide_db_id = institutions[team.people_db_id]
                team.save()
            else:
                self.stdout.write(f" - miss {team}")

        # import ID people

        self.stdout.write("\n\nPEOPLE:")

        for person in Person.objects.filter(lide_db_id=None).exclude(keycloak_id=None):
            lp = lide.get_person_by_sso_id(person.keycloak_id)
            if lp:
                person.lide_db_id = lp.id
                person.save()
                self.stdout.write(f"+ found {person}")
