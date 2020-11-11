import pytest

from ..models import Person, PersonEvent

pytestmark = pytest.mark.django_db


def has_status(person, status):
    person.refresh_from_db(fields=["status"])
    return person.status == status


def test_citizen_to_supporter_flow_1(date_gen, person, person_event_factory):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.REGISTRATION
    )
    assert has_status(person, Person.CITIZEN)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.CITIZEN)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.SUPPORTER)

    assert PersonEvent.objects.filter(
        person=person,
        date=event.date,
        event=PersonEvent.SUPPORTER_BEGIN,
        is_auto=True,
        note="Splněny podmínky registrovaného příznivce (žádost a ověření).",
    ).exists()

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.REGISTRATION,
    ]


def test_citizen_to_supporter_flow_2(date_gen, person, person_event_factory):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.REGISTRATION
    )
    assert has_status(person, Person.CITIZEN)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.CITIZEN)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.SUPPORTER)

    assert PersonEvent.objects.filter(
        person=person,
        date=event.date,
        event=PersonEvent.SUPPORTER_BEGIN,
        is_auto=True,
        note="Splněny podmínky registrovaného příznivce (žádost a ověření).",
    ).exists()

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.REGISTRATION,
    ]


def test_old_supporter_got_reverified_and_applied_again(
    date_gen, person, person_event_factory
):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.CITIZEN)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.SUPPORTER)

    assert PersonEvent.objects.filter(
        person=person,
        date=event.date,
        event=PersonEvent.SUPPORTER_BEGIN,
        is_auto=True,
        note="Splněny podmínky registrovaného příznivce (žádost a ověření).",
    ).exists()

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_END_REQUESTED
    )
    assert has_status(person, Person.CITIZEN)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_CANCELLED
    )
    assert has_status(person, Person.CITIZEN)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.CITIZEN)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.SUPPORTER)

    assert PersonEvent.objects.filter(
        person=person,
        date=event.date,
        event=PersonEvent.SUPPORTER_BEGIN,
        is_auto=True,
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


def test_supporter_verification_cancelled_and_renewed(
    date_gen, person, person_event_factory
):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.CITIZEN)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.SUPPORTER)

    assert PersonEvent.objects.filter(
        person=person,
        date=event.date,
        event=PersonEvent.SUPPORTER_BEGIN,
        is_auto=True,
        note="Splněny podmínky registrovaného příznivce (žádost a ověření).",
    ).exists()

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_CANCELLED
    )
    assert has_status(person, Person.CITIZEN)  # important!

    assert PersonEvent.objects.filter(
        person=person,
        date=event.date,
        event=PersonEvent.SUPPORTER_END,
        is_auto=True,
        note="Zrušen status registrovaného příznivce na základě storna ověření identity.",
    ).exists()

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.SUPPORTER)

    assert PersonEvent.objects.filter(
        person=person,
        date=event.date,
        event=PersonEvent.SUPPORTER_BEGIN,
        is_auto=True,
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
