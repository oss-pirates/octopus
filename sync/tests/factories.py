from factory import Faker, SubFactory
from factory.django import DjangoModelFactory

from organization.tests.factories import TeamFactory

from ..models import MailtrainTeamShare


class MailtrainTeamShareFactory(DjangoModelFactory):
    team = SubFactory(TeamFactory)
    namespace_id = Faker("pyint")

    class Meta:
        model = MailtrainTeamShare
