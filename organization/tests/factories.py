from factory import Faker, SubFactory
from factory.django import DjangoModelFactory

from people.tests.factories import PersonFactory

from ..models import Group, GroupConfig, GroupMembership, Team, TeamMembership


class TeamFactory(DjangoModelFactory):
    name = Faker("company")
    type = Team.Type.TEAM
    shortcut_part = Faker("pystr", min_chars=4, max_chars=4)

    class Meta:
        model = Team


class TeamMembershipFactory(DjangoModelFactory):
    team = SubFactory(TeamFactory)
    person = SubFactory(PersonFactory)
    role = TeamMembership.Role.MEMBER

    class Meta:
        model = TeamMembership


class GroupFactory(DjangoModelFactory):
    name = Faker("company")
    team = SubFactory(TeamFactory)
    rejman_code = Faker("pystr", min_chars=6, max_chars=6)

    class Meta:
        model = Group


class GroupMembershipFactory(DjangoModelFactory):
    group = SubFactory(GroupFactory)
    person = SubFactory(PersonFactory)

    class Meta:
        model = GroupMembership


class GroupConfigFactory(DjangoModelFactory):
    name = Faker("company")
    team_type = Team.Type.TEAM

    class Meta:
        model = GroupConfig
