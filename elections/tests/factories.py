from factory import Faker, Sequence, SubFactory
from factory.django import DjangoModelFactory

from organization.tests.factories import TeamFactory

from ..models import Candidate, CandidatesList, Election


class ElectionFactory(DjangoModelFactory):
    type = Election.MUNICIPAL
    year = Faker("year")

    class Meta:
        model = Election


class CandidatesListFactory(DjangoModelFactory):
    election = SubFactory(ElectionFactory)
    type = CandidatesList.SOLO
    title = Faker("city")
    elected_num = Faker("random_digit_not_null")
    substitutes_num = Faker("random_digit_not_null")
    team = SubFactory(TeamFactory)

    class Meta:
        model = CandidatesList


class CandidateFactory(DjangoModelFactory):
    candidates_list = SubFactory(CandidatesListFactory)
    number = Sequence(int)
    first_name = Faker("first_name")
    last_name = Faker("first_name")

    class Meta:
        model = Candidate
