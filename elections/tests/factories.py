from factory import Faker, Sequence, SubFactory
from factory.django import DjangoModelFactory

from organization.tests.factories import TeamFactory

from ..models import (
    Candidate,
    CandidatesList,
    CandidatesListParty,
    Election,
    ElectionParty,
)


class ElectionFactory(DjangoModelFactory):
    type = Election.Type.MUNICIPAL
    year = Faker("year")

    class Meta:
        model = Election


class ElectionPartyFactory(DjangoModelFactory):
    name = Faker("company")
    shortcut = Faker("company")

    class Meta:
        model = ElectionParty


class CandidatesListFactory(DjangoModelFactory):
    election = SubFactory(ElectionFactory)
    type = CandidatesList.Type.SOLO
    location = Faker("city")
    elected_num = Faker("random_digit_not_null")
    team = SubFactory(TeamFactory)

    class Meta:
        model = CandidatesList


class CandidatesListPartyFactory(DjangoModelFactory):
    candidates_list = SubFactory(CandidatesListFactory)
    election_party = SubFactory(ElectionPartyFactory)

    class Meta:
        model = CandidatesListParty


class CandidateFactory(DjangoModelFactory):
    candidates_list = SubFactory(CandidatesListFactory)
    nominated_by = SubFactory(ElectionPartyFactory)
    affiliation = SubFactory(ElectionPartyFactory)
    number = Sequence(int)
    first_name = Faker("first_name")
    last_name = Faker("first_name")

    class Meta:
        model = Candidate
