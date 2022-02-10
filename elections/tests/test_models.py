import random

import pytest
from faker import Faker

from people.models import Person

pytestmark = pytest.mark.django_db

fake = Faker()


def test_candidate__update_from_person(person, candidate_factory):
    candidate = candidate_factory(person=person)
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.degree_before_name = fake.prefix()
    person.degree_after_name = fake.suffix()
    person.birth_date = fake.date_of_birth()
    person.official_sex = random.choice((Person.MALE, Person.FEMALE))
    person.save()
    candidate.update_from_person()
    assert candidate.first_name == person.official_first_name
    assert candidate.last_name == person.official_last_name
    assert candidate.degree_before_name == person.degree_before_name
    assert candidate.degree_after_name == person.degree_after_name
    assert candidate.birth_date == person.birth_date
    assert candidate.official_sex == person.official_sex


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
    person.official_sex = random.choice((Person.MALE, Person.FEMALE))
    person.save()
    candidate.update_from_person()
    assert candidate.first_name != person.official_first_name
    assert candidate.last_name != person.official_last_name
    assert candidate.degree_before_name != person.degree_before_name
    assert candidate.degree_after_name != person.degree_after_name
    assert candidate.birth_date != person.birth_date
    assert candidate.official_sex != person.official_sex


def test_candidate__save__update_from_person(person, candidate_factory):
    candidate = candidate_factory(person=person)
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.degree_before_name = fake.prefix()
    person.degree_after_name = fake.suffix()
    person.birth_date = fake.date_of_birth()
    person.official_sex = random.choice((Person.MALE, Person.FEMALE))
    person.save()
    candidate.save()
    assert candidate.first_name == person.official_first_name
    assert candidate.last_name == person.official_last_name
    assert candidate.degree_before_name == person.degree_before_name
    assert candidate.degree_after_name == person.degree_after_name
    assert candidate.birth_date == person.birth_date
    assert candidate.official_sex == person.official_sex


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
    person.official_sex = random.choice((Person.MALE, Person.FEMALE))
    person.save()
    candidate.save()
    assert candidate.first_name != person.official_first_name
    assert candidate.last_name != person.official_last_name
    assert candidate.degree_before_name != person.degree_before_name
    assert candidate.degree_after_name != person.degree_after_name
    assert candidate.birth_date != person.birth_date
    assert candidate.official_sex != person.official_sex
