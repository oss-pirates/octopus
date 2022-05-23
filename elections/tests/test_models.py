import random

import pytest
from faker import Faker

from people.models import Person

from ..models import Election

pytestmark = pytest.mark.django_db

fake = Faker()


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
    candidates_list_factory(election=election, elected_num=7, substitutes_num=2)


def test_candidate_list__solo_type_gets_title_from_party(
    candidates_list, election_party
):
    assert candidates_list.title is None
    candidates_list.parties.add(election_party)
    assert candidates_list.title == election_party.name
