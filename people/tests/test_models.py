from datetime import date

import pytest

from ..models import Person, PersonEvent

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.ORDINARY, True),
        (Person.SUPPORTER, False),
        (Person.MEMBER, False),
        (Person.SUSPENDED, False),
        (Person.DEAD, False),
    ],
)
def test_person__can_apply_for_supporter(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.can_apply_for_supporter is expected


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.ORDINARY, True),
        (Person.SUPPORTER, True),
        (Person.MEMBER, False),
        (Person.SUSPENDED, False),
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


@pytest.mark.parametrize("initial_status", all_statuses)
@pytest.mark.parametrize(
    "event",
    [
        PersonEvent.REGISTRATION,
        PersonEvent.NOTIFICATION_SENT,
        PersonEvent.REMINDER_SENT,
    ],
)
def test_person_event__no_effect_on_status(
    initial_status, event, person_factory, person_event_factory
):
    person = person_factory(status=initial_status)
    person_event_factory(person=person, event=event)
    assert person.status == initial_status
