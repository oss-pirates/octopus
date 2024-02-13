import random

import pytest
from faker import Faker

from people.models import Person

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture(autouse=True)
def automock_update_related_candidates():
    pass


@pytest.fixture(autouse=True)
def automock_update_related_agents():
    pass


def test_update_related_candidates(person, candidate_factory):
    candidate = candidate_factory(person=person)
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.degree_before_name = fake.prefix()
    person.degree_after_name = fake.suffix()
    person.birth_date = fake.date_of_birth()
    person.official_sex = random.choice((Person.Sex.MALE, Person.Sex.FEMALE))
    person.save()
    candidate.refresh_from_db()
    assert candidate.first_name == person.official_first_name
    assert candidate.last_name == person.official_last_name
    assert candidate.degree_before_name == person.degree_before_name
    assert candidate.degree_after_name == person.degree_after_name
    assert candidate.birth_date == person.birth_date
    assert candidate.official_sex == person.official_sex


def test_update_related_candidates__is_frozen(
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
    person.save()
    candidate.refresh_from_db()
    assert candidate.first_name != person.official_first_name
    assert candidate.last_name != person.official_last_name
    assert candidate.degree_before_name != person.degree_before_name
    assert candidate.degree_after_name != person.degree_after_name
    assert candidate.birth_date != person.birth_date
    assert candidate.official_sex != person.official_sex


def test_update_related_agents__agent(person, candidates_list_factory):
    candidates_list = candidates_list_factory(agent=person)
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.contact_email = fake.ascii_email()
    person.phone = fake.pystr()
    person.databox_id = fake.pystr()
    person.permanent_address_name = fake.ascii_email()
    person.permanent_address_street = fake.street_name()
    person.permanent_address_city = fake.city()
    person.permanent_address_zip = fake.postcode()
    person.save()
    candidates_list.refresh_from_db()
    assert candidates_list.agent_first_name == person.official_first_name
    assert candidates_list.agent_last_name == person.official_last_name
    assert candidates_list.agent_address == person.permanent_address_in_line
    assert candidates_list.agent_email == person.contact_email
    assert candidates_list.agent_phone == person.phone
    assert candidates_list.agent_databox_id == person.databox_id


def test_update_related_agents__agent__is_frozen(person, candidates_list_factory):
    candidates_list = candidates_list_factory(is_frozen=True, agent=person)
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.contact_email = fake.ascii_email()
    person.phone = fake.pystr()
    person.databox_id = fake.pystr()
    person.permanent_address_name = fake.ascii_email()
    person.permanent_address_street = fake.street_name()
    person.permanent_address_city = fake.city()
    person.permanent_address_zip = fake.postcode()
    person.save()
    candidates_list.refresh_from_db()
    assert candidates_list.agent_first_name != person.official_first_name
    assert candidates_list.agent_last_name != person.official_last_name
    assert candidates_list.agent_address != person.permanent_address_in_line
    assert candidates_list.agent_email != person.contact_email
    assert candidates_list.agent_phone != person.phone
    assert candidates_list.agent_databox_id != person.databox_id


def test_update_related_agents__agent_substitute(person, candidates_list_factory):
    candidates_list = candidates_list_factory(agent_substitute=person)
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.contact_email = fake.ascii_email()
    person.phone = fake.pystr()
    person.databox_id = fake.pystr()
    person.permanent_address_name = fake.ascii_email()
    person.permanent_address_street = fake.street_name()
    person.permanent_address_city = fake.city()
    person.permanent_address_zip = fake.postcode()
    person.save()
    candidates_list.refresh_from_db()
    assert candidates_list.agent_substitute_first_name == person.official_first_name
    assert candidates_list.agent_substitute_last_name == person.official_last_name
    assert candidates_list.agent_substitute_address == person.permanent_address_in_line
    assert candidates_list.agent_substitute_email == person.contact_email
    assert candidates_list.agent_substitute_phone == person.phone
    assert candidates_list.agent_substitute_databox_id == person.databox_id


def test_update_related_agents__agent_substitute__is_frozen(
    person, candidates_list_factory
):
    candidates_list = candidates_list_factory(is_frozen=True, agent_substitute=person)
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.contact_email = fake.ascii_email()
    person.phone = fake.pystr()
    person.databox_id = fake.pystr()
    person.permanent_address_name = fake.ascii_email()
    person.permanent_address_street = fake.street_name()
    person.permanent_address_city = fake.city()
    person.permanent_address_zip = fake.postcode()
    person.save()
    candidates_list.refresh_from_db()
    assert candidates_list.agent_substitute_first_name != person.official_first_name
    assert candidates_list.agent_substitute_last_name != person.official_last_name
    assert candidates_list.agent_substitute_address != person.permanent_address_in_line
    assert candidates_list.agent_substitute_email != person.contact_email
    assert candidates_list.agent_substitute_phone != person.phone
    assert candidates_list.agent_substitute_databox_id != person.databox_id
