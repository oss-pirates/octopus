from factory import Faker, SubFactory
from factory.django import DjangoModelFactory

from people.tests.factories import PersonFactory

from ..models import Team, TeamMembership


class TeamFactory(DjangoModelFactory):
    name = Faker("company")
    type = Team.TEAM
    shortcut_part = Faker("pystr", min_chars=4, max_chars=4)

    class Meta:
        model = Team


class TeamMembershipFactory(DjangoModelFactory):
    team = SubFactory(TeamFactory)
    person = SubFactory(PersonFactory)
    role = TeamMembership.MEMBER

    class Meta:
        model = TeamMembership
