"""
Tests of model people.Person
"""

import random

import pytest
from django.db.utils import IntegrityError
from faker import Faker
from passlib.hash import sha512_crypt

from emails.models import EmailAccount
from emails.utils import SMTP_PASS_BYTES

from ..models import Person, PersonEvent
from .utils import create_member, create_suspended_member_by_payment

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture(autouse=True)
def person_events_side_effects_mock(mocker):
    mocker.patch("people.models.person_event.process_email_account")
    mocker.patch("people.models.person_event.process_team_membership")
    mocker.patch("people.models.person_event.send_person_event_notifications")


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.Status.PERSON, True),
        (Person.Status.SUPPORTER, False),
        (Person.Status.MEMBER, False),
        (Person.Status.SUSPENDED_MEMBER, False),
        (Person.Status.SUSPENDED_SUPPORTER, False),
        (Person.Status.DEAD, False),
    ],
)
def test_can_apply_for_supporter(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.can_apply_for_supporter is expected


def test_can_apply_for_supporter__banned(person_factory):
    person = person_factory(status=Person.Status.PERSON, is_supporter_banned=True)
    assert person.can_apply_for_supporter is False


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.Status.PERSON, True),
        (Person.Status.SUPPORTER, True),
        (Person.Status.MEMBER, False),
        (Person.Status.SUSPENDED_MEMBER, False),
        (Person.Status.SUSPENDED_SUPPORTER, False),
        (Person.Status.DEAD, False),
    ],
)
def test_can_apply_for_membership(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.can_apply_for_membership is expected


def test_can_apply_for_membership__banned(person_factory):
    person = person_factory(status=Person.Status.PERSON, is_membership_banned=True)
    assert person.can_apply_for_membership is False


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.Status.PERSON, True),
        (Person.Status.SUPPORTER, False),
        (Person.Status.MEMBER, False),
        (Person.Status.SUSPENDED_MEMBER, False),
        (Person.Status.SUSPENDED_SUPPORTER, False),
        (Person.Status.DEAD, False),
    ],
)
def test_can_change_home_team(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.can_change_home_team is expected


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.Status.PERSON, False),
        (Person.Status.SUPPORTER, True),
        (Person.Status.MEMBER, False),
        (Person.Status.SUSPENDED_MEMBER, False),
        (Person.Status.SUSPENDED_SUPPORTER, False),
        (Person.Status.DEAD, False),
    ],
)
def test_is_supporter(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.is_supporter is expected


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.Status.PERSON, False),
        (Person.Status.SUPPORTER, True),
        (Person.Status.MEMBER, False),
        (Person.Status.SUSPENDED_MEMBER, False),
        (Person.Status.SUSPENDED_SUPPORTER, True),
        (Person.Status.DEAD, False),
    ],
)
def test_is_supporter_like(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.is_supporter_like is expected


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.Status.PERSON, False),
        (Person.Status.SUPPORTER, False),
        (Person.Status.MEMBER, True),
        (Person.Status.SUSPENDED_MEMBER, False),
        (Person.Status.SUSPENDED_SUPPORTER, False),
        (Person.Status.DEAD, False),
    ],
)
def test_is_member(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.is_member is expected


def test_is_candidate__no(person):
    assert person.is_candidate is False


def test_is_candidate__yes(person, candidate_factory):
    candidate_factory(person=person)
    assert person.is_candidate is True


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.Status.PERSON, False),
        (Person.Status.SUPPORTER, False),
        (Person.Status.MEMBER, True),
        (Person.Status.SUSPENDED_MEMBER, True),
        (Person.Status.SUSPENDED_SUPPORTER, False),
        (Person.Status.DEAD, False),
    ],
)
def test_is_member_like(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.is_member_like is expected


@pytest.mark.parametrize(
    "display_first_name, display_last_name, expected",
    [
        ("Henry", "Morgan", "Henry Morgan"),
        ("William", None, "William"),
        (None, "Kidd", "Kidd"),
    ],
)
def test_display_name(person_factory, display_first_name, display_last_name, expected):
    person = person_factory(
        official_first_name=None,
        official_last_name=None,
        display_first_name=display_first_name,
        display_last_name=display_last_name,
        is_display_name_approved=True,
    )
    assert person.display_name == expected
    assert person.is_display_name_approved is True


@pytest.mark.parametrize(
    "official_first_name, official_last_name, expected",
    [
        ("Henry", "Morgan", "Henry Morgan"),
        ("William", None, "William"),
        (None, "Kidd", "Kidd"),
    ],
)
def test_display_name__not_approved(
    person_factory, official_first_name, official_last_name, expected
):
    person = person_factory(
        official_first_name=official_first_name,
        official_last_name=official_last_name,
        is_display_name_approved=False,
    )
    assert person.display_name == expected
    assert person.is_display_name_approved is False


@pytest.mark.parametrize(
    "official_first_name, official_last_name, expected",
    [
        ("Calico", "Jack", "Calico Jack"),
        ("Francis", None, "Francis"),
        (None, "Drake", "Drake"),
    ],
)
def test_display_name__fallback_to_official(
    person_factory, official_first_name, official_last_name, expected
):
    person = person_factory(
        display_first_name=None,
        display_last_name=None,
        official_first_name=official_first_name,
        official_last_name=official_last_name,
        is_display_name_approved=True,
    )
    assert person.display_name == expected
    assert person.is_display_name_approved is False


def test_display_name__no_name(person_factory):
    person = person_factory(
        id=666,
        display_first_name=None,
        display_last_name=None,
        official_first_name=None,
        official_last_name=None,
        is_display_name_approved=True,
    )
    assert person.display_name == "bezejmenný 666"
    assert person.is_display_name_approved is False


@pytest.mark.parametrize(
    "degree_before_name, official_first_name, official_last_name, degree_after_name, expected",
    [
        ("Ing.", "Howell", "Davis", "Ph.D.", "Ing. Howell Davis, Ph.D."),
        (None, "Anny", None, None, "Anny"),
        ("JUDr.", None, "Bonney", None, "JUDr. Bonney"),
    ],
)
def test_official_name(
    person_factory,
    degree_before_name,
    official_first_name,
    official_last_name,
    degree_after_name,
    expected,
):
    person = person_factory(
        degree_before_name=degree_before_name,
        official_first_name=official_first_name,
        official_last_name=official_last_name,
        degree_after_name=degree_after_name,
    )
    assert person.official_name == expected


def test_official_name__no_name(person_factory):
    person = person_factory(
        id=42,
        degree_before_name=None,
        official_first_name=None,
        official_last_name=None,
        degree_after_name=None,
    )
    assert person.official_name == "bezejmenný 42"


def test_display_name__same_as_official(person_factory):
    person = person_factory(
        id=42,
        official_first_name="John",
        official_last_name="Wick",
        display_first_name="John",
        display_last_name="Wick",
        is_display_name_approved=True,
    )
    assert person.display_first_name is None
    assert person.display_last_name is None
    assert person.is_display_name_approved is False


@pytest.mark.parametrize(
    "official_first_name, display_first_name, approved, expected",
    [
        ("Bobin", "Bob", False, "Bobin"),
        ("Francis", "Franko", True, "Franko"),
    ],
)
def test_first_name(
    person_factory, official_first_name, display_first_name, approved, expected
):
    person = person_factory(
        official_first_name=official_first_name,
        display_first_name=display_first_name,
        is_display_name_approved=approved,
    )
    assert person.first_name == expected


@pytest.mark.parametrize(
    "official_last_name, display_last_name, approved, expected",
    [
        ("Blacky", "Black", False, "Blacky"),
        ("Nostradamus", "Nostry", True, "Nostry"),
    ],
)
def test_last_name(
    person_factory, official_last_name, display_last_name, approved, expected
):
    person = person_factory(
        official_last_name=official_last_name,
        display_last_name=display_last_name,
        is_display_name_approved=approved,
    )
    assert person.last_name == expected


@pytest.mark.parametrize(
    "permanent_address_name, permanent_address_street, permanent_address_city, permanent_address_zip, expected",
    [
        (
            "Půdní byt",
            "Tovární 1",
            "Praha",
            "77900",
            "Půdní byt, Tovární 1, 77900 Praha",
        ),
        (None, "U splavu 8/94", "Neplavov", "12789", "U splavu 8/94, 12789 Neplavov"),
    ],
)
def test_permanent_address_in_line(
    person_factory,
    permanent_address_name,
    permanent_address_street,
    permanent_address_city,
    permanent_address_zip,
    expected,
):
    person = person_factory(
        permanent_address_name=permanent_address_name,
        permanent_address_street=permanent_address_street,
        permanent_address_city=permanent_address_city,
        permanent_address_zip=permanent_address_zip,
    )
    assert person.permanent_address_in_line == expected


@pytest.mark.parametrize(
    "status, event, expected",
    [
        # NOTE: jen pár namátkových příkladů, je tam moc kombinací
        (Person.Status.PERSON, PersonEvent.Event.SUPPORTER_APPLIED, True),
        (Person.Status.PERSON, PersonEvent.Event.MEMBERSHIP_APPLIED, True),
        (Person.Status.PERSON, PersonEvent.Event.PAYMENT_NOTIFICATION, False),
        (Person.Status.MEMBER, PersonEvent.Event.PAYMENT_PAIRED, True),
        (Person.Status.MEMBER, PersonEvent.Event.SUSPENSION_END, False),
        (Person.Status.DEAD, PersonEvent.Event.MEMBERSHIP_APPLIED, False),
    ],
)
def test_can_event_happen(person_factory, status, event, expected):
    person = person_factory(status=status)
    assert person.can_event_happen(event) == expected


@pytest.mark.parametrize(
    "is_membership_banned, is_supporter_banned, event, expected",
    [
        (False, False, PersonEvent.Event.SUPPORTER_BAN, True),
        (False, True, PersonEvent.Event.SUPPORTER_BAN, False),
        (True, False, PersonEvent.Event.SUPPORTER_BAN, True),
        (True, True, PersonEvent.Event.SUPPORTER_BAN, False),
        (False, False, PersonEvent.Event.MEMBERSHIP_BAN, True),
        (False, True, PersonEvent.Event.MEMBERSHIP_BAN, True),
        (True, False, PersonEvent.Event.MEMBERSHIP_BAN, False),
        (True, True, PersonEvent.Event.MEMBERSHIP_BAN, False),
        (False, False, PersonEvent.Event.SUPPORTER_BAN_END, False),
        (False, True, PersonEvent.Event.SUPPORTER_BAN_END, True),
        (True, False, PersonEvent.Event.SUPPORTER_BAN_END, False),
        (True, True, PersonEvent.Event.SUPPORTER_BAN_END, True),
        (False, False, PersonEvent.Event.MEMBERSHIP_BAN_END, False),
        (False, True, PersonEvent.Event.MEMBERSHIP_BAN_END, False),
        (True, False, PersonEvent.Event.MEMBERSHIP_BAN_END, True),
        (True, True, PersonEvent.Event.MEMBERSHIP_BAN_END, True),
    ],
)
def test_can_event_happen__ban(
    person_factory, is_membership_banned, is_supporter_banned, event, expected
):
    person = person_factory(
        is_membership_banned=is_membership_banned,
        is_supporter_banned=is_supporter_banned,
    )
    assert person.can_event_happen(event) == expected


def test_can_event_happen__guest_membership_end__not_guest_member(person_factory):
    person = person_factory(status=Person.Status.MEMBER)
    assert person.can_event_happen(PersonEvent.Event.GUEST_MEMBERSHIP_END) is False


def test_can_event_happen__guest_membership_end__is_guest_member(
    person_factory, guest_team
):
    person = person_factory(status=Person.Status.MEMBER, guest_team=guest_team)
    assert person.can_event_happen(PersonEvent.Event.GUEST_MEMBERSHIP_END) is True


def test_username_clean(person):
    person.username = "Henry.Morgan"
    person.save()
    assert person.username_clean == "henry.morgan"


def test_username_clean__remove(person_factory):
    person = person_factory(username="Thomas.Tew")
    person.username = None
    person.save()
    assert person.username_clean is None


def test_registration_email_clean(person):
    person.registration_email = "Henry.Morgan@Pirate.sea"
    person.save()
    assert person.registration_email_clean == "henry.morgan@pirate.sea"


def test_username__is_unique_case_insensitive(person_factory):
    person_factory(username="William.Kidd")
    with pytest.raises(IntegrityError):
        person_factory(username="william.kidd")


def test_registration_email__is_unique_case_insensitive(person_factory):
    person_factory(registration_email="William.Kidd@Pirate.sea")
    with pytest.raises(IntegrityError):
        person_factory(registration_email="william.kidd@pirate.sea")


@pytest.mark.parametrize("email", ["Henry.Morgan@Pirati.CZ", "william.kidd@pirati.cz"])
def test_registration_email__banned(person, email):
    person.registration_email = email
    with pytest.raises(ValueError) as excinfo:
        person.save()
    assert str(excinfo.value) == "Email @pirati.cz nelze použít jako registrační."


def test_home_team__region(person, teams_set):
    person.home_team = teams_set["ks_a"]
    person.save()
    assert person.region == teams_set["ks_a"]
    assert person.district is None


def test_home_team__district(person, teams_set):
    person.home_team = teams_set["ms_b"]
    person.save()
    assert person.region == teams_set["ks_b"]
    assert person.district == teams_set["ms_b"]


def test_home_team__wrong_type(person, teams_set):
    person.home_team = teams_set["kf_a"]
    with pytest.raises(ValueError) as excinfo:
        person.save()
    assert str(excinfo.value) == "Wrong type of home_team."


def test_home_team__clean(person_factory, teams_set):
    person = person_factory(home_team=teams_set["ms_b"])
    assert person.region == teams_set["ks_b"]
    assert person.district == teams_set["ms_b"]
    person.home_team = None
    person.save()
    assert person.region is None
    assert person.district is None


def test_home_team__change_district_to_region(person_factory, teams_set):
    person = person_factory(home_team=teams_set["ms_b"])
    assert person.region == teams_set["ks_b"]
    assert person.district == teams_set["ms_b"]
    person.home_team = teams_set["ks_b"]
    person.save()
    assert person.region == teams_set["ks_b"]
    assert person.district is None


def test_home_team_full_name__none(person_factory):
    person = person_factory()
    assert person.home_team_full_name() == ""


def test_home_team_full_name__region(person_factory, teams_set):
    person = person_factory(home_team=teams_set["ks_a"])
    assert person.home_team_full_name() == "KS A"


def test_home_team_full_name__district(person_factory, teams_set):
    person = person_factory(home_team=teams_set["ms_a"])
    assert person.home_team_full_name() == "KS A – MS A"


def test_update_pirate_email(person_factory, email_account_factory, mocker):
    person = person_factory(username="Blackbeard")
    mocker.patch.object(person, "update_pirate_email")
    email_account_factory(person=person, email="blackbeard@pirati.cz")
    mocker.stopall()
    person.update_pirate_email()
    assert person.pirate_email == "blackbeard@pirati.cz"


def test_update_pirate_email__has_old_alias(
    person_factory, email_account_factory, mocker
):
    person = person_factory(username="Blackbeard")
    mocker.patch.object(person, "update_pirate_email")
    email_account_factory(person=person, email="old.username@pirati.cz")
    email_account_factory(person=person, email="blackbeard@pirati.cz")
    mocker.stopall()
    person.update_pirate_email()
    assert person.pirate_email == "blackbeard@pirati.cz"


def test_update_pirate_email__has_non_username_email(
    person_factory, email_account_factory, mocker
):
    person = person_factory(username="Blackbeard")
    mocker.patch.object(person, "update_pirate_email")
    email_account_factory(person=person, email="old.username@pirati.cz")
    mocker.stopall()
    person.update_pirate_email()
    assert person.pirate_email == "old.username@pirati.cz"


def test_update_pirate_email__none(person_factory):
    person = person_factory(username="Blackbeard")
    person.update_pirate_email()
    assert person.pirate_email is None


def test_update_pirate_email__set_contact_email(
    person_factory, email_account_factory, mocker
):
    person = person_factory(
        username="Blackbeard",
        contact_email=fake.ascii_email(),
        contact_email_visibility=Person.Visibility.SHOW_TO_ADMINISTRATION,
    )
    mocker.patch.object(person, "update_pirate_email")
    email_account_factory(person=person, email="blackbeard@pirati.cz")
    mocker.stopall()
    person.update_pirate_email()
    assert person.pirate_email == "blackbeard@pirati.cz"
    assert person.contact_email == "blackbeard@pirati.cz"
    assert person.contact_email_visibility == Person.Visibility.SHOW_TO_ANYONE


def test_update_pirate_email__clear_contact_email(
    person_factory, email_account_factory, mocker
):
    person = person_factory(
        username="Blackbeard",
        contact_email=fake.ascii_email(),
        contact_email_visibility=Person.Visibility.SHOW_TO_ADMINISTRATION,
    )
    mocker.patch.object(person, "update_pirate_email")
    account = email_account_factory(person=person, email="blackbeard@pirati.cz")
    mocker.stopall()
    person.update_pirate_email()
    assert person.pirate_email == "blackbeard@pirati.cz"
    assert person.contact_email == "blackbeard@pirati.cz"
    assert person.contact_email_visibility == Person.Visibility.SHOW_TO_ANYONE
    mocker.patch.object(person, "update_pirate_email")
    account.is_active = False
    account.save()
    mocker.stopall()
    person.update_pirate_email()
    assert person.pirate_email is None
    assert person.contact_email is None
    assert person.contact_email_visibility == Person.Visibility.SHOW_TO_ADMINISTRATION


def test_update_pirate_email__update_group_alias(
    person_factory, email_account_factory, mocker, group, group_membership_factory
):
    person = person_factory(username="Blackbeard")
    group_membership_factory(group=group, person=person)
    group_account = email_account_factory(group=group)
    mocker.patch.object(person, "update_pirate_email")
    email_account_factory(person=person, email="blackbeard@pirati.cz")
    mocker.stopall()
    person.update_pirate_email()
    group_account.refresh_from_db(fields=["alias_targets"])
    assert group_account.alias_targets == ["blackbeard@pirati.cz"]


def test_update_pirate_email__update_group_alias__clear(
    person_factory, email_account_factory, mocker, group, group_membership_factory
):
    person = person_factory(username="Blackbeard")
    group_membership_factory(group=group, person=person)
    group_account = email_account_factory(group=group)
    mocker.patch.object(person, "update_pirate_email")
    account = email_account_factory(person=person, email="blackbeard@pirati.cz")
    mocker.stopall()
    person.update_pirate_email()
    group_account.refresh_from_db(fields=["alias_targets"])
    assert group_account.alias_targets == ["blackbeard@pirati.cz"]
    mocker.patch.object(person, "update_pirate_email")
    account.is_active = False
    account.save()
    mocker.stopall()
    person.update_pirate_email()
    group_account.refresh_from_db(fields=["alias_targets"])
    assert group_account.alias_targets == [person.registration_email]


def test_get_pirate_email_account(person_factory, email_account_factory):
    person = person_factory(username="Blackbeard")
    account = email_account_factory(person=person, email="blackbeard@pirati.cz")
    assert person.get_pirate_email_account() == account


def test_get_pirate_email_account__has_old_alias(person_factory, email_account_factory):
    person = person_factory(username="Blackbeard")
    email_account_factory(person=person, email="old.username@pirati.cz")
    account = email_account_factory(person=person, email="blackbeard@pirati.cz")
    assert person.get_pirate_email_account() == account


def test_get_pirate_email_account__has_non_username_email(
    person_factory, email_account_factory
):
    person = person_factory(username="Blackbeard")
    account = email_account_factory(person=person, email="old.username@pirati.cz")
    assert person.get_pirate_email_account() == account


def test_get_pirate_email_account__has_mailbox_and_alias(person, email_account_factory):
    email_account_factory(person=person, email="aaa@pirati.cz")
    account = email_account_factory(
        person=person, email="bbb@pirati.cz", type=EmailAccount.Type.MAILBOX
    )
    email_account_factory(person=person, email="ccc@pirati.cz")
    assert person.get_pirate_email_account() == account


def test_get_pirate_email_account__none(person_factory):
    person = person_factory(username="Blackbeard")
    assert person.get_pirate_email_account() is None


def test_contact_addresses_is_same(person_factory):
    person = person_factory(
        permanent_address_name=fake.company(),
        permanent_address_street=fake.street_address(),
        permanent_address_city=fake.city(),
        permanent_address_zip=fake.postcode(),
        contact_address_name=fake.company(),
        contact_address_street=fake.street_address(),
        contact_address_city=fake.city(),
        contact_address_zip=fake.postcode(),
        contact_address_is_same=True,
    )
    person.refresh_from_db()
    assert person.contact_address_name == person.permanent_address_name
    assert person.contact_address_street == person.permanent_address_street
    assert person.contact_address_city == person.permanent_address_city
    assert person.contact_address_zip == person.permanent_address_zip
    assert person.contact_address_is_same is True


def test_contact_addresses_is_not_same(person_factory):
    name = fake.company()
    street = fake.street_address()
    city = fake.city()
    zip = fake.postcode()
    person = person_factory(
        permanent_address_name=fake.company(),
        permanent_address_street=fake.street_address(),
        permanent_address_city=fake.city(),
        permanent_address_zip=fake.postcode(),
        contact_address_name=name,
        contact_address_street=street,
        contact_address_city=city,
        contact_address_zip=zip,
        contact_address_is_same=False,
    )
    person.refresh_from_db()
    assert person.contact_address_name == name
    assert person.contact_address_street == street
    assert person.contact_address_city == city
    assert person.contact_address_zip == zip
    assert person.contact_address_is_same is False


def test_contact_addresses_is_same__by_values(person_factory):
    name = fake.company()
    street = fake.street_address()
    city = fake.city()
    zip = fake.postcode()
    person = person_factory(
        permanent_address_name=name,
        permanent_address_street=street,
        permanent_address_city=city,
        permanent_address_zip=zip,
        contact_address_name=name,
        contact_address_street=street,
        contact_address_city=city,
        contact_address_zip=zip,
        contact_address_is_same=False,
    )
    person.refresh_from_db()
    assert person.contact_address_name == person.permanent_address_name
    assert person.contact_address_street == person.permanent_address_street
    assert person.contact_address_city == person.permanent_address_city
    assert person.contact_address_zip == person.permanent_address_zip
    assert person.contact_address_is_same is True


def test_is_suspended_by_payment__suspended_by_payment(
    person, person_event_factory, date_gen
):
    create_suspended_member_by_payment(person, person_event_factory, date_gen)
    assert person.is_suspended_by_payment is True


def test_is_suspended_by_payment__suspended_by_other_reason(
    person, person_event_factory, date_gen
):
    create_member(person, person_event_factory, date_gen)
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert person.is_suspended_by_payment is False


def test_is_suspended_by_payment__multiple_suspensions(
    person, person_event_factory, date_gen
):
    create_suspended_member_by_payment(person, person_event_factory, date_gen)
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert person.is_suspended_by_payment is True


def test_is_suspended_by_payment__not_suspended(person, person_event_factory, date_gen):
    create_member(person, person_event_factory, date_gen)
    assert person.is_suspended_by_payment is False


def test_set_name_of_user__official_name(user):
    person = user.person
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.display_first_name = None
    person.display_last_name = None
    person.save()
    user.refresh_from_db()
    assert user.first_name == person.official_first_name
    assert user.last_name == person.official_last_name


def test_set_name_of_user__display_name__not_approved(user):
    person = user.person
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.display_first_name = fake.first_name()
    person.display_last_name = fake.last_name()
    person.is_display_name_approved = False
    person.save()
    user.refresh_from_db()
    assert user.first_name == person.official_first_name
    assert user.last_name == person.official_last_name


def test_set_name_of_user__display_name__approved(user):
    person = user.person
    person.official_first_name = fake.first_name()
    person.official_last_name = fake.last_name()
    person.display_first_name = fake.first_name()
    person.display_last_name = fake.last_name()
    person.is_display_name_approved = True
    person.save()
    user.refresh_from_db()
    assert user.first_name == person.display_first_name
    assert user.last_name == person.display_last_name


def test_set_name_of_user__unknown(user):
    person = user.person
    person.official_first_name = None
    person.official_last_name = None
    person.display_first_name = None
    person.display_last_name = None
    person.save()
    user.refresh_from_db()
    assert user.first_name is not None
    assert user.last_name is not None


@pytest.mark.parametrize("home_team", ["ks_a", "ms_a"])
def test_guest_team__same_as_home_team(person_factory, teams_set, home_team):
    person = person_factory(home_team=teams_set[home_team])
    person.guest_team = teams_set[home_team]
    with pytest.raises(ValueError) as excinfo:
        person.save()
    assert str(excinfo.value) == "Wrong guest team."


def test_guest_team__same_as_region(person_factory, teams_set):
    person = person_factory(home_team=teams_set["ms_a"])
    person.guest_team = teams_set["ks_a"]
    with pytest.raises(ValueError) as excinfo:
        person.save()
    assert str(excinfo.value) == "Wrong guest team."


def test_guest_team__wrong_type(person_factory, teams_set):
    person = person_factory(home_team=teams_set["ms_a"])
    person.guest_team = teams_set["kf_b"]
    with pytest.raises(ValueError) as excinfo:
        person.save()
    assert str(excinfo.value) == "Wrong type of guest team."


@pytest.mark.parametrize("home_team", ["ks_a", "ms_a"])
@pytest.mark.parametrize("guest_team", ["ks_b", "ms_b", "ms_a2"])
def test_guest_team(person_factory, teams_set, home_team, guest_team):
    person = person_factory(home_team=teams_set[home_team])
    person.guest_team = teams_set[guest_team]
    try:
        person.save()
    except ValueError:
        pytest.fail()


def test_is_guest_member__yes(person_factory, teams_set):
    person = person_factory(guest_team=teams_set["ms_a"])
    assert person.is_guest_member is True


def test_is_guest_member__no(person_factory):
    person = person_factory(guest_team=None)
    assert person.is_guest_member is False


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


def test_reset_smtp_password(person):
    password = person.reset_smtp_password()
    person.refresh_from_db(fields=["smtp_password"])
    assert len(password) >= SMTP_PASS_BYTES
    assert sha512_crypt.verify(password, person.smtp_password)


def test_update_email_accounts__registration_email_not_changed(person, mocker):
    m_update = mocker.patch("people.models.person.update_person_email_aliases")
    person.save()
    m_update.assert_not_called()


def test_update_email_accounts__registration_email_changed(person, mocker):
    m_update = mocker.patch("people.models.person.update_person_email_aliases")
    person.registration_email = fake.ascii_email()
    person.save()
    m_update.assert_called_once_with(person)
