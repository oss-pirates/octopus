from datetime import date

import pytest

from ..models import Person, PersonEvent

pytestmark = pytest.mark.django_db


def test_citizen_to_supporter_flow_1(person, person_event_factory):
    assert person.status == Person.CITIZEN

    person_event_factory(
        person=person, date=date(2020, 1, 1), event=PersonEvent.REGISTRATION
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.CITIZEN

    person_event_factory(
        person=person, date=date(2020, 1, 2), event=PersonEvent.SUPPORTER_APPLIED
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.CITIZEN

    person_event_factory(
        person=person, date=date(2020, 1, 3), event=PersonEvent.VERIFICATION_DONE
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUPPORTER
    assert PersonEvent.objects.filter(
        person=person,
        date=date(2020, 1, 3),
        event=PersonEvent.SUPPORTER_BEGIN,
        is_system=True,
        note="Splněny podmínky registrovaného příznivce (žádost a ověření).",
    ).exists()

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.REGISTRATION,
    ]


def test_citizen_to_supporter_flow_2(person, person_event_factory):
    assert person.status == Person.CITIZEN

    person_event_factory(
        person=person, date=date(2020, 1, 1), event=PersonEvent.REGISTRATION
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.CITIZEN

    person_event_factory(
        person=person, date=date(2020, 1, 2), event=PersonEvent.VERIFICATION_DONE
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.CITIZEN

    person_event_factory(
        person=person, date=date(2020, 1, 3), event=PersonEvent.SUPPORTER_APPLIED
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUPPORTER
    assert PersonEvent.objects.filter(
        person=person,
        date=date(2020, 1, 3),
        event=PersonEvent.SUPPORTER_BEGIN,
        is_system=True,
        note="Splněny podmínky registrovaného příznivce (žádost a ověření).",
    ).exists()

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.REGISTRATION,
    ]


def test_old_supporter_got_reverified_and_applied_again(person, person_event_factory):
    person_event_factory(
        person=person, date=date(2020, 1, 1), event=PersonEvent.SUPPORTER_APPLIED
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.CITIZEN

    person_event_factory(
        person=person, date=date(2020, 1, 2), event=PersonEvent.VERIFICATION_DONE
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUPPORTER
    assert PersonEvent.objects.filter(
        person=person,
        date=date(2020, 1, 2),
        event=PersonEvent.SUPPORTER_BEGIN,
        is_system=True,
        note="Splněny podmínky registrovaného příznivce (žádost a ověření).",
    ).exists()

    person_event_factory(
        person=person, date=date(2020, 1, 3), event=PersonEvent.SUPPORTER_END_REQUESTED
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.CITIZEN

    person_event_factory(
        person=person, date=date(2020, 1, 4), event=PersonEvent.VERIFICATION_CANCELLED
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.CITIZEN

    person_event_factory(
        person=person, date=date(2020, 1, 5), event=PersonEvent.VERIFICATION_DONE
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.CITIZEN  # important!

    person_event_factory(
        person=person, date=date(2020, 1, 6), event=PersonEvent.SUPPORTER_APPLIED
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUPPORTER
    assert PersonEvent.objects.filter(
        person=person,
        date=date(2020, 1, 6),
        event=PersonEvent.SUPPORTER_BEGIN,
        is_system=True,
        note="Splněny podmínky registrovaného příznivce (žádost a ověření).",
    ).exists()

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.VERIFICATION_CANCELLED,
        PersonEvent.SUPPORTER_END_REQUESTED,
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_APPLIED,
    ]


def test_supporter_verification_cancelled_and_renewed(person, person_event_factory):
    person_event_factory(
        person=person, date=date(2020, 1, 1), event=PersonEvent.VERIFICATION_DONE
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.CITIZEN

    person_event_factory(
        person=person, date=date(2020, 1, 2), event=PersonEvent.SUPPORTER_APPLIED
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUPPORTER
    assert PersonEvent.objects.filter(
        person=person,
        date=date(2020, 1, 2),
        event=PersonEvent.SUPPORTER_BEGIN,
        is_system=True,
        note="Splněny podmínky registrovaného příznivce (žádost a ověření).",
    ).exists()

    person_event_factory(
        person=person, date=date(2020, 1, 3), event=PersonEvent.VERIFICATION_CANCELLED
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.CITIZEN  # important!
    assert PersonEvent.objects.filter(
        person=person,
        date=date(2020, 1, 3),
        event=PersonEvent.SUPPORTER_END,
        is_system=True,
        note="Zrušen status registrovaného příznivce na základě storna ověření identity.",
    ).exists()

    person_event_factory(
        person=person, date=date(2020, 1, 4), event=PersonEvent.VERIFICATION_DONE
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUPPORTER
    assert PersonEvent.objects.filter(
        person=person,
        date=date(2020, 1, 4),
        event=PersonEvent.SUPPORTER_BEGIN,
        is_system=True,
        note="Splněny podmínky registrovaného příznivce (žádost a ověření).",
    ).exists()

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_END,
        PersonEvent.VERIFICATION_CANCELLED,
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_DONE,
    ]
