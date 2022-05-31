import random

import pytest
from faker import Faker

from people.models import Person

from ..config import PIRATES_PARTY_SHORTCUT
from ..models import Election

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture
def pirates(election_party_factory):
    return election_party_factory(
        name="Česká pirátská strana", shortcut=PIRATES_PARTY_SHORTCUT
    )


def test_candidate__update_from_person(person, candidate_factory):
    candidate = candidate_factory(person=person)
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.degree_before_name = fake.prefix()
    person.degree_after_name = fake.suffix()
    person.birth_date = fake.date_of_birth()
    person.official_sex = random.choice((Person.Sex.MALE, Person.Sex.FEMALE))
    person.permanent_address_name = fake.name()
    person.permanent_address_street = fake.street_name()
    person.permanent_address_zip = fake.postcode()
    person.permanent_address_city = fake.city()
    candidate.update_from_person()
    assert candidate.first_name == person.official_first_name
    assert candidate.last_name == person.official_last_name
    assert candidate.degree_before_name == person.degree_before_name
    assert candidate.degree_after_name == person.degree_after_name
    assert candidate.birth_date == person.birth_date
    assert candidate.official_sex == person.official_sex
    assert candidate.permanent_address == person.permanent_address_in_line


def test_candidate__update_from_person__is_frozen(
    person, candidate_factory, candidates_list_factory
):
    candidates_list = candidates_list_factory(is_frozen=True)
    candidate = candidate_factory(person=person, candidates_list=candidates_list)
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.degree_before_name = fake.prefix()
    person.degree_after_name = fake.suffix()
    person.birth_date = fake.date_of_birth()
    person.official_sex = random.choice((Person.Sex.MALE, Person.Sex.FEMALE))
    person.permanent_address_name = fake.name()
    person.permanent_address_street = fake.street_name()
    person.permanent_address_zip = fake.postcode()
    person.permanent_address_city = fake.city()
    candidate.update_from_person()
    assert candidate.first_name != person.official_first_name
    assert candidate.last_name != person.official_last_name
    assert candidate.degree_before_name != person.degree_before_name
    assert candidate.degree_after_name != person.degree_after_name
    assert candidate.birth_date != person.birth_date
    assert candidate.official_sex != person.official_sex
    assert candidate.permanent_address != person.permanent_address_in_line


def test_candidate__save__update_from_person(person, candidate_factory):
    candidate = candidate_factory(person=person)
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.degree_before_name = fake.prefix()
    person.degree_after_name = fake.suffix()
    person.birth_date = fake.date_of_birth()
    person.official_sex = random.choice((Person.Sex.MALE, Person.Sex.FEMALE))
    person.permanent_address_name = fake.name()
    person.permanent_address_street = fake.street_name()
    person.permanent_address_zip = fake.postcode()
    person.permanent_address_city = fake.city()
    candidate.save()
    assert candidate.first_name == person.official_first_name
    assert candidate.last_name == person.official_last_name
    assert candidate.degree_before_name == person.degree_before_name
    assert candidate.degree_after_name == person.degree_after_name
    assert candidate.birth_date == person.birth_date
    assert candidate.official_sex == person.official_sex
    assert candidate.permanent_address == person.permanent_address_in_line


def test_candidate__save__update_from_person__is_frozen(
    person, candidate_factory, candidates_list_factory
):
    candidates_list = candidates_list_factory(is_frozen=True)
    candidate = candidate_factory(person=person, candidates_list=candidates_list)
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.degree_before_name = fake.prefix()
    person.degree_after_name = fake.suffix()
    person.birth_date = fake.date_of_birth()
    person.official_sex = random.choice((Person.Sex.MALE, Person.Sex.FEMALE))
    person.permanent_address_name = fake.name()
    person.permanent_address_street = fake.street_name()
    person.permanent_address_zip = fake.postcode()
    person.permanent_address_city = fake.city()
    candidate.save()
    assert candidate.first_name != person.official_first_name
    assert candidate.last_name != person.official_last_name
    assert candidate.degree_before_name != person.degree_before_name
    assert candidate.degree_after_name != person.degree_after_name
    assert candidate.birth_date != person.birth_date
    assert candidate.official_sex != person.official_sex
    assert candidate.permanent_address != person.permanent_address_in_line


def test_candidate__is_nominated_by_pirates__yes(pirates, candidate_factory):
    candidate = candidate_factory(nominated_by=pirates)
    assert candidate.is_nominated_by_pirates is True


def test_candidate__is_nominated_by_pirates__no(candidate_factory):
    candidate = candidate_factory(nominated_by__shortcut="Ni")
    assert candidate.is_nominated_by_pirates is False


@pytest.mark.parametrize(
    "election_type,elected_num,number,expected",
    [
        (Election.Type.SENATE, 1, 1, True),
        (Election.Type.PRESIDENT, 1, 1, True),
        (Election.Type.PARLIMENT, 21, 3, True),
        (Election.Type.PARLIMENT, 21, 15, True),
        (Election.Type.EUROPEAN, 21, 3, True),
        (Election.Type.EUROPEAN, 21, 15, True),
        (Election.Type.REGIONAL, 21, 3, True),
        (Election.Type.REGIONAL, 21, 15, True),
        (Election.Type.MUNICIPAL, 21, 3, True),
        (Election.Type.MUNICIPAL, 21, 15, False),
    ],
)
def test_candidate__is_photo_and_profile_mandatory__nominated_by_pirates(
    candidate_factory, pirates, election_type, elected_num, number, expected
):
    candidate = candidate_factory(
        candidates_list__election__type=election_type,
        candidates_list__elected_num=elected_num,
        nominated_by=pirates,
        number=number,
    )
    assert candidate.is_photo_and_profile_mandatory is expected


@pytest.mark.parametrize(
    "election_type,elected_num,number,expected",
    [
        (Election.Type.SENATE, 1, 1, False),
        (Election.Type.PRESIDENT, 1, 1, False),
        (Election.Type.PARLIMENT, 21, 3, False),
        (Election.Type.EUROPEAN, 21, 3, False),
        (Election.Type.REGIONAL, 21, 3, False),
        (Election.Type.MUNICIPAL, 21, 3, False),
    ],
)
def test_candidate__is_photo_and_profile_mandatory__nominated_by_other(
    candidate_factory, election_type, elected_num, number, expected
):
    candidate = candidate_factory(
        candidates_list__election__type=election_type,
        candidates_list__elected_num=elected_num,
        nominated_by__shortcut="Potato",
        number=number,
    )
    assert candidate.is_photo_and_profile_mandatory is expected


def test_candidate_list__save__check_extended_head_num(candidates_list_factory):
    with pytest.raises(ValueError):
        candidates_list_factory(elected_num=21, extended_head_num=2)


def test_candidate_list__save__check_substitutes__municipal__too_many_elected(
    election_factory, candidates_list_factory
):
    election = election_factory(type=Election.Type.MUNICIPAL)
    with pytest.raises(ValueError):
        candidates_list_factory(election=election, elected_num=8, substitutes_num=2)


def test_candidate_list__save__check_substitutes__municipal__too_many_substitutes(
    election_factory, candidates_list_factory
):
    election = election_factory(type=Election.Type.MUNICIPAL)
    with pytest.raises(ValueError):
        candidates_list_factory(election=election, elected_num=7, substitutes_num=3)


def test_candidate_list__save__check_substitutes__municipal__ok(
    election_factory, candidates_list_factory
):
    election = election_factory(type=Election.Type.MUNICIPAL)
    try:
        candidates_list_factory(election=election, elected_num=7, substitutes_num=2)
    except ValueError:
        pytest.fail()


def test_candidate_list__solo_type_gets_title_from_party(
    candidates_list, election_party
):
    assert candidates_list.title is None
    candidates_list.parties.add(election_party)
    assert candidates_list.title == election_party.name
