from datetime import date

import pytest

from ..models import Person, PersonEvent

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.CITIZEN, True),
        (Person.SUPPORTER, False),
        (Person.MEMBER, False),
        (Person.SUSPENDED_MEMBER, False),
        (Person.SUSPENDED_SUPPORTER, False),
        (Person.DEAD, False),
    ],
)
def test_person__can_apply_for_supporter(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.can_apply_for_supporter is expected


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.CITIZEN, True),
        (Person.SUPPORTER, True),
        (Person.MEMBER, False),
        (Person.SUSPENDED_MEMBER, False),
        (Person.SUSPENDED_SUPPORTER, False),
        (Person.DEAD, False),
    ],
)
def test_person__can_apply_for_membership(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.can_apply_for_membership is expected


@pytest.mark.parametrize(
    "display_first_name, display_last_name, expected",
    [
        ("Henry", "Morgan", "Henry Morgan"),
        ("William", None, "William"),
        (None, "Kidd", "Kidd"),
    ],
)
def test_person__display_name(
    person_factory, display_first_name, display_last_name, expected
):
    person = person_factory(
        display_first_name=display_first_name, display_last_name=display_last_name
    )
    assert person.display_name == expected


@pytest.mark.parametrize(
    "official_first_name, official_last_name, expected",
    [
        ("Calico", "Jack", "Calico Jack"),
        ("Francis", None, "Francis"),
        (None, "Drake", "Drake"),
    ],
)
def test_person__display_name__fallback_to_official(
    person_factory, official_first_name, official_last_name, expected
):
    person = person_factory(
        display_first_name=None,
        display_last_name=None,
        official_first_name=official_first_name,
        official_last_name=official_last_name,
    )
    assert person.display_name == expected


def test_person__display_name__no_name(person_factory):
    person = person_factory(
        id=666,
        display_first_name=None,
        display_last_name=None,
        official_first_name=None,
        official_last_name=None,
    )
    assert person.display_name == "bezejmenný 666"


@pytest.mark.parametrize(
    "degree_before_name, official_first_name, official_last_name, degree_after_name, expected",
    [
        ("Ing.", "Howell", "Davis", "Ph.D.", "Ing. Howell Davis Ph.D."),
        (None, "Anny", None, None, "Anny"),
        ("JUDr.", None, "Bonney", None, "JUDr. Bonney"),
    ],
)
def test_person__official_name(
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


def test_person__official_name__no_name(person_factory):
    person = person_factory(
        id=42,
        degree_before_name=None,
        official_first_name=None,
        official_last_name=None,
        degree_after_name=None,
    )
    assert person.official_name == "bezejmenný 42"


@pytest.mark.parametrize(
    "status, event, expected",
    [
        # NOTE: jen pár namátkových příkladů, je tam moc kombinací
        (Person.CITIZEN, PersonEvent.SUPPORTER_APPLIED, True),
        (Person.CITIZEN, PersonEvent.MEMBERSHIP_APPLIED, True),
        (Person.CITIZEN, PersonEvent.PAYMENT_DONE, False),
        (Person.MEMBER, PersonEvent.PAYMENT_DONE, True),
        (Person.MEMBER, PersonEvent.SUSPENSION_END, False),
        (Person.DEAD, PersonEvent.MEMBERSHIP_APPLIED, False),
    ],
)
def test_person__can_event_happen(person_factory, status, event, expected):
    person = person_factory(status=status)
    assert person.can_event_happen(event) == expected


@pytest.mark.parametrize(
    "status, event",
    [
        # NOTE: jen pár namátkových příkladů, je tam moc kombinací
        (Person.MEMBER, PersonEvent.SUPPORTER_APPLIED),
        (Person.CITIZEN, PersonEvent.PAYMENT_DONE),
        (Person.MEMBER, PersonEvent.SUSPENSION_END),
        (Person.DEAD, PersonEvent.MEMBERSHIP_APPLIED),
    ],
)
def test_person_event__unexpected_event(
    person_factory, person_event_factory, status, event
):
    person = person_factory(status=status)
    with pytest.raises(ValueError) as excinfo:
        person_event_factory(person=person, event=event)
    msg = "Nepovolená událost '{}' pro osobu ID '{}' se statusem '{}'".format(
        event, person.id, status
    )
    assert str(excinfo.value) == msg


def test_person_event__get_events_list(person_factory, person_event_factory):
    person = person_factory()
    another = person_factory()

    person_event_factory(
        person=person, date=date(2020, 1, 1), event=PersonEvent.REGISTRATION
    )
    person_event_factory(
        person=another, date=date(2020, 1, 2), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    person_event_factory(
        person=person, date=date(2020, 1, 3), event=PersonEvent.SUPPORTER_APPLIED
    )

    expected = [
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.REGISTRATION,
    ]
    assert PersonEvent.get_events_list(person) == expected


def test_person_event__get_events_list__ordering(person, person_event_factory):
    person_event_factory(
        person=person, date=date(2020, 1, 1), event=PersonEvent.REGISTRATION
    )
    person_event_factory(
        person=person, date=date(2020, 1, 2), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    person_event_factory(
        person=person, date=date(2020, 1, 1), event=PersonEvent.SUPPORTER_APPLIED
    )

    expected = [
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.REGISTRATION,
    ]
    assert PersonEvent.get_events_list(person) == expected


def test_person_event__verification(person_factory, person_event_factory):
    person = person_factory(is_verified=False)
    person_event_factory(person=person, event=PersonEvent.VERIFICATION_DONE)
    person.refresh_from_db(fields=["is_verified"])
    assert person.is_verified is True


def test_person_event__verification_cancel(person_factory, person_event_factory):
    person = person_factory(is_verified=True)
    person_event_factory(person=person, event=PersonEvent.VERIFICATION_CANCELLED)
    person.refresh_from_db(fields=["is_verified"])
    assert person.is_verified is False


def test_person_event__verification_cancel__of_supporter(
    person_factory, person_event_factory
):
    person = person_factory(is_verified=True, status=Person.SUPPORTER)
    person_event_factory(person=person, event=PersonEvent.VERIFICATION_CANCELLED)
    person.refresh_from_db(fields=["is_verified", "status"])
    assert person.is_verified is False
    assert person.status == Person.CITIZEN


def test_person_event__supporter_begin(person_factory, person_event_factory):
    person = person_factory(status=Person.CITIZEN)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUPPORTER


def test_person_event__supporter_end(person_factory, person_event_factory):
    person = person_factory(status=Person.SUPPORTER)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.CITIZEN


def test_person_event__supporter_end_requested(person_factory, person_event_factory):
    person = person_factory(status=Person.SUPPORTER)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_END_REQUESTED)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.CITIZEN
