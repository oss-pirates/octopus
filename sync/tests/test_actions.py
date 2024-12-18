import re

import pytest
from faker import Faker

from organization.models import Team
from people.models import Person, PersonActionLog

from ..actions import (
    anonymize_person,
    change_username,
    deactivate_person,
    delete_person,
    get_anonymous_username,
    reactivate_person,
)

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture(autouse=True)
def automock_update_person_internal_email():
    pass


def test_change_username(person, user, mocker):
    m_update = mocker.patch("sync.actions.update_username_in_other_systems")
    old_username = person.username
    new_username = fake.user_name()
    change_username(person, new_username, user, "do it")
    person.refresh_from_db(fields=["username"])
    assert person.username == new_username
    assert PersonActionLog.objects.filter(
        action=PersonActionLog.Action.CHANGE_USERNAME,
        user=user,
        person=person,
        username=new_username,
        previous_username=old_username,
        octopus_id=person.id,
        note="do it",
    ).exists()
    m_update.assert_called_once_with(person)


def test_get_anonymous_username():
    username = get_anonymous_username()
    assert re.match(r"anonym[0-9]{3,5}", username)


def test_get_anonymous_username__exists_collision(mocker, person_factory):
    mocker.patch("sync.actions.random.randint", side_effect=[200, 666])
    person_factory(username="anonym200")
    username = get_anonymous_username()
    assert username == "anonym666"


def test_anonymize_person(person_factory, user, team_factory, mocker):
    m_update = mocker.patch("sync.actions.update_username_in_other_systems")
    m_deactivate = mocker.patch("sync.actions.deactivate_user_in_other_systems")
    person = person_factory(
        birth_date=fake.date(),
        can_be_contacted=True,
        citizenship=fake.pystr(),
        contact_address_city=fake.pystr(),
        contact_address_name=fake.pystr(),
        contact_address_street=fake.pystr(),
        contact_address_visibility=Person.Visibility.SHOW_TO_ANYONE,
        contact_address_zip=fake.pystr(),
        contact_by_koks=True,
        contact_email=fake.ascii_email(),
        contact_email_visibility=Person.Visibility.SHOW_TO_ANYONE,
        contact_for_donations=True,
        criminal_record=fake.pystr(),
        databox_id=fake.pystr(),
        databox_id_visibility=Person.Visibility.SHOW_TO_ANYONE,
        degree_after_name=fake.suffix(),
        degree_before_name=fake.prefix(),
        display_first_name=fake.first_name(),
        display_last_name=fake.last_name(),
        gender=Person.Gender.MALE,
        home_team=team_factory(type=Team.Type.KS),
        is_active=True,
        is_display_name_approved=True,
        is_verified=True,
        occupation=fake.pystr(),
        official_first_name=fake.first_name(),
        official_last_name=fake.last_name(),
        official_sex=Person.Sex.MALE,
        past_political_membership=fake.pystr(),
        permanent_address_city=fake.pystr(),
        permanent_address_name=fake.pystr(),
        permanent_address_street=fake.pystr(),
        permanent_address_zip=fake.pystr(),
        phone=fake.pystr(),
        phone_visibility=Person.Visibility.SHOW_TO_ANYONE,
        registration_email=fake.ascii_email(),
        sms_for_cf=True,
        sms_info=True,
        sms_voting=True,
    )
    person.interest_tags = [fake.pystr()]
    person.nalodeni_tags = [fake.pystr()]
    person.skill_tags = [fake.pystr()]
    old_username = person.username
    registration_email = person.registration_email
    anonymize_person(person, user, "too late")
    person.refresh_from_db()
    assert re.match(r"anonym[0-9]{3,5}", person.username)
    assert person.applying_first_time is None
    assert person.birth_date is None
    assert person.can_be_contacted is False
    assert person.citizenship is None
    assert person.contact_address_city is None
    assert person.contact_address_name is None
    assert person.contact_address_street is None
    assert person.contact_address_visibility == Person.Visibility.SHOW_TO_ADMINISTRATION
    assert person.contact_address_zip is None
    assert person.contact_by_koks is False
    assert person.contact_email is None
    assert person.contact_email_visibility == Person.Visibility.SHOW_TO_ADMINISTRATION
    assert person.contact_for_donations is False
    assert person.criminal_record is None
    assert person.databox_id is None
    assert person.databox_id_visibility == Person.Visibility.SHOW_TO_ADMINISTRATION
    assert person.degree_after_name is None
    assert person.degree_before_name is None
    assert person.display_first_name is None
    assert person.display_last_name is None
    assert person.gender is None
    assert person.home_team is None
    assert person.interest_tags == []
    assert person.is_active is False
    assert person.is_display_name_approved is False
    assert person.is_verified is False
    assert person.nalodeni_tags == []
    assert person.occupation is None
    assert person.official_first_name is None
    assert person.official_last_name is None
    assert person.official_sex is None
    assert person.past_political_membership is None
    assert person.permanent_address_city is None
    assert person.permanent_address_name is None
    assert person.permanent_address_street is None
    assert person.permanent_address_zip is None
    assert person.phone is None
    assert person.phone_visibility == Person.Visibility.SHOW_TO_ADMINISTRATION
    assert person.registration_email == registration_email
    assert person.skill_tags == []
    assert person.sms_for_cf is False
    assert person.sms_info is False
    assert person.sms_voting is False
    assert PersonActionLog.objects.filter(
        action=PersonActionLog.Action.ANONYMIZE,
        user=user,
        person=person,
        username=person.username,
        previous_username=old_username,
        octopus_id=person.id,
        note="too late",
    ).exists()
    m_update.assert_called_once_with(person)
    m_deactivate.assert_called_once_with(person)


def test_delete_person(person_factory, user, mocker):
    m_forum = mocker.patch("sync.actions.delete_forum_user")
    m_keycloak = mocker.patch("sync.actions.delete_keycloak_user")
    m_zulip = mocker.patch("sync.actions.deactivate_zulip_user")
    forum_id = fake.pyint()
    keycloak_id = fake.uuid4()
    zulip_id = fake.pyint()
    person = person_factory(
        forum_id=forum_id, keycloak_id=keycloak_id, zulip_id=zulip_id
    )
    username = person.username
    octopus_id = person.id
    delete_person(person, user, "bye")
    assert not Person.objects.filter(id=octopus_id).exists()
    assert PersonActionLog.objects.filter(
        action=PersonActionLog.Action.DELETE,
        user=user,
        username=username,
        octopus_id=octopus_id,
        note="bye",
    ).exists()
    m_forum.delay.assert_called_once_with(forum_id)
    m_keycloak.delay.assert_called_once_with(keycloak_id)
    m_zulip.delay.assert_called_once_with(zulip_id)


def test_deactivate_person(person_factory, user, mocker):
    m_keycloak = mocker.patch("sync.tasks.deactivate_keycloak_user")
    m_zulip = mocker.patch("sync.tasks.deactivate_zulip_user")
    keycloak_id = fake.uuid4()
    zulip_id = fake.pyint()
    person = person_factory(keycloak_id=keycloak_id, zulip_id=zulip_id)
    username = person.username
    deactivate_person(person, user, "idk")
    person.refresh_from_db()
    assert person.is_active is False
    assert PersonActionLog.objects.filter(
        action=PersonActionLog.Action.DEACTIVATE,
        user=user,
        person=person,
        username=username,
        octopus_id=person.id,
        note="idk",
    ).exists()
    m_keycloak.delay.assert_called_once_with(keycloak_id)
    m_zulip.delay.assert_called_once_with(zulip_id)


def test_reactivate_person(person_factory, user, mocker):
    m_keycloak = mocker.patch("sync.tasks.reactivate_keycloak_user")
    m_zulip = mocker.patch("sync.tasks.reactivate_zulip_user")
    keycloak_id = fake.uuid4()
    zulip_id = fake.pyint()
    person = person_factory(keycloak_id=keycloak_id, zulip_id=zulip_id, is_active=False)
    username = person.username
    reactivate_person(person, user, "idk")
    person.refresh_from_db()
    assert person.is_active is True
    assert PersonActionLog.objects.filter(
        action=PersonActionLog.Action.REACTIVATE,
        user=user,
        person=person,
        username=username,
        octopus_id=person.id,
        note="idk",
    ).exists()
    m_keycloak.delay.assert_called_once_with(keycloak_id)
    m_zulip.delay.assert_called_once_with(zulip_id)
