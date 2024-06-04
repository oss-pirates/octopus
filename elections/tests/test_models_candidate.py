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


def test_update_from_person(person, candidate_factory):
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


def test_update_from_person__is_frozen(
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


def test_save__update_from_person(person, candidate_factory):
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


def test_save__update_from_person__is_frozen(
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


def test_is_nominated_by_pirates__yes(pirates, candidate_factory):
    candidate = candidate_factory(nominated_by=pirates)
    assert candidate.is_nominated_by_pirates is True


def test_is_nominated_by_pirates__no(candidate_factory):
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
def test_must_be_member_or_supporter__nominated_by_pirates(
    candidate_factory, pirates, election_type, elected_num, number, expected
):
    candidate = candidate_factory(
        candidates_list__election__type=election_type,
        candidates_list__elected_num=elected_num,
        nominated_by=pirates,
        number=number,
    )
    assert candidate.must_be_member_or_supporter is expected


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
def test_must_be_member_or_supporter__nominated_by_other(
    candidate_factory, election_type, elected_num, number, expected
):
    candidate = candidate_factory(
        candidates_list__election__type=election_type,
        candidates_list__elected_num=elected_num,
        nominated_by__shortcut="Potato",
        number=number,
    )
    assert candidate.must_be_member_or_supporter is expected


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
def test_is_photo_and_profile_mandatory__nominated_by_pirates(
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
def test_is_photo_and_profile_mandatory__nominated_by_other(
    candidate_factory, election_type, elected_num, number, expected
):
    candidate = candidate_factory(
        candidates_list__election__type=election_type,
        candidates_list__elected_num=elected_num,
        nominated_by__shortcut="Potato",
        number=number,
    )
    assert candidate.is_photo_and_profile_mandatory is expected


@pytest.mark.parametrize(
    "number,expected",
    [
        (1, "lídr"),
        (2, "čelo"),
        (3, "čelo"),
        (4, "3/7"),
        (6, "3/7"),
        (7, "ostatní"),
        (14, "ostatní"),
        (15, "náhradník"),
    ],
)
def test_position(candidate_factory, number, expected):
    candidate = candidate_factory(candidates_list__elected_num=14, number=number)
    assert candidate.position() == expected


@pytest.mark.parametrize(
    "number,expected",
    [
        (1, "lídr"),
        (2, "čelo"),
        (4, "čelo"),
        (5, "3/7"),
        (9, "3/7"),
        (10, "ostatní"),
        (14, "ostatní"),
        (15, "navíc"),
        (21, "navíc"),
        (22, "náhradník"),
    ],
)
def test_position__with_substitute(candidate_factory, number, expected):
    candidate = candidate_factory(
        candidates_list__election__type=Election.Type.REGIONAL,
        candidates_list__elected_num=14,
        candidates_list__substitutes_num=7,
        number=number,
    )
    assert candidate.position() == expected


@pytest.mark.parametrize(
    "election_type, expected_call",
    [
        (Election.Type.SENATE, True),
        (Election.Type.PRESIDENT, False),
        (Election.Type.PARLIMENT, True),
        (Election.Type.EUROPEAN, True),
        (Election.Type.REGIONAL, True),
        (Election.Type.MUNICIPAL, False),
    ],
)
def test_save__add_candidate_to_candidates_groups(
    candidate_factory, election_type, expected_call, mocker
):
    m_add = mocker.patch("elections.models.add_candidate_to_candidates_groups")
    candidate = candidate_factory(
        candidates_list__election__type=election_type,
    )
    if expected_call:
        m_add.assert_called_once_with(candidate)
    else:
        m_add.assert_not_called()


@pytest.mark.parametrize(
    "election_type, expected_call",
    [
        (Election.Type.SENATE, True),
        (Election.Type.PRESIDENT, False),
        (Election.Type.PARLIMENT, True),
        (Election.Type.EUROPEAN, True),
        (Election.Type.REGIONAL, True),
        (Election.Type.MUNICIPAL, False),
    ],
)
def test_delete__remove_candidate_from_candidates_groups(
    candidate_factory, election_type, expected_call, mocker
):
    m_remove = mocker.patch("elections.models.remove_candidate_from_candidates_groups")
    candidate = candidate_factory(
        candidates_list__election__type=election_type,
    )
    candidate.delete()
    if expected_call:
        m_remove.assert_called_once_with(candidate)
    else:
        m_remove.assert_not_called()


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.Status.PERSON, False),
        (Person.Status.MEMBER, True),
        (Person.Status.SUSPENDED_MEMBER, False),
        (Person.Status.SUPPORTER, True),
        (Person.Status.SUSPENDED_SUPPORTER, False),
        (Person.Status.DEAD, False),
    ],
)
def test_is_member_or_supporter(person_factory, candidate_factory, status, expected):
    person = person_factory(status=status)
    candidate = candidate_factory(person=person)
    assert candidate.is_member_or_supporter is expected
