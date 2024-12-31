import pytest

from ..models import Person, PersonEvent
from ..models.person_event import (
    NOTE_MEMBERSHIP_BEGIN,
    NOTE_MEMBERSHIP_EXPULSED,
    NOTE_SUPPORTER_BEGIN,
    NOTE_SUPPORTER_END_BY_MEMBERSHIP,
    NOTE_SUPPORTER_END_UNVERIFIED,
    NOTE_SUSPENSION_PAYMENT_END,
)
from .utils import create_member, create_member_former_supporter, create_supporter

pytestmark = pytest.mark.django_db


def has_status(person, status):
    person.refresh_from_db(fields=["status"])
    return person.status == status


def is_verified(person):
    person.refresh_from_db(fields=["is_verified"])
    return person.is_verified


def test_verification_repeated_and_cancelled(date_gen, person, person_event_factory):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)
    assert not is_verified(person)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)
    assert not is_verified(person)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)
    assert is_verified(person)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)
    assert is_verified(person)  # stále ověřen

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)
    assert is_verified(person)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.VERIFICATION_CANCELLED,
    )
    assert has_status(person, Person.Status.PERSON)
    assert not is_verified(person)  # ověření zrušeno

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)
    assert is_verified(person)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.VERIFICATION_CANCELLED,
        PersonEvent.Event.VERIFICATION_DONE,
    ]


def test_citizen_to_supporter__not_verified__last_event_acceptation(
    date_gen, person, person_event_factory
):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_ACCEPTED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUPPORTER_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.SUPPORTER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
    ]


def test_citizen_to_supporter__not_verified__last_event_verification(
    date_gen, person, person_event_factory
):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_ACCEPTED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUPPORTER_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.SUPPORTER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_BEGIN,
    ]


def test_citizen_to_supporter__already_verified(date_gen, person, person_event_factory):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_ACCEPTED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUPPORTER_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.SUPPORTER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
    ]


def test_citizen_to_supporter__verification_cancelled(
    date_gen, person, person_event_factory
):
    create_supporter(person, person_event_factory, date_gen)

    event = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.VERIFICATION_CANCELLED,
    )
    assert not is_verified(person)
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUPPORTER_END_UNVERIFIED,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_END_UNVERIFIED,
    ).exists()
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert is_verified(person)
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUPPORTER_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.SUPPORTER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
        PersonEvent.Event.VERIFICATION_CANCELLED,
        PersonEvent.Event.SUPPORTER_END_UNVERIFIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_BEGIN,
    ]


def test_citizen_to_supporter__not_verified__rejected(
    date_gen, person, person_event_factory
):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_REJECTED
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_REJECTED,
    ]


def test_citizen_to_supporter__not_verified__rejected__last_event_verification(
    date_gen, person, person_event_factory
):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_REJECTED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.SUPPORTER_REJECTED,
        PersonEvent.Event.VERIFICATION_DONE,
    ]


def test_citizen_to_supporter__already_verified__rejected(
    date_gen, person, person_event_factory
):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_REJECTED
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.SUPPORTER_REJECTED,
    ]


def test_supporter__end_requested_and_applied_again(
    date_gen, person, person_event_factory
):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_END
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_ACCEPTED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUPPORTER_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.SUPPORTER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
        PersonEvent.Event.SUPPORTER_END,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
    ]


def test_supporter__end_requested_and_new_verification(
    date_gen, person, person_event_factory
):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_END
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
        PersonEvent.Event.SUPPORTER_END,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
    ]


def test_supporter__suspended_and_renewed(date_gen, person, person_event_factory):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert has_status(person, Person.Status.SUSPENDED_SUPPORTER)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_END,
    )
    assert has_status(person, Person.Status.SUPPORTER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
        PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
        PersonEvent.Event.SUPPORTER_SUSPENSION_END,
    ]


def test_supporter__suspended_and_ended(date_gen, person, person_event_factory):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert has_status(person, Person.Status.SUSPENDED_SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_END
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
        PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
        PersonEvent.Event.SUPPORTER_SUSPENSION_END,
        PersonEvent.Event.SUPPORTER_END,
    ]


def test_supporter__death(date_gen, person, person_event_factory):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.DEATH
    )
    assert has_status(person, Person.Status.DEAD)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
        PersonEvent.Event.SUPPORTER_END,
        PersonEvent.Event.DEATH,
    ]


def test_supporter__suspended_death(date_gen, person, person_event_factory):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert has_status(person, Person.Status.SUSPENDED_SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.DEATH
    )
    assert has_status(person, Person.Status.DEAD)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
        PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
        PersonEvent.Event.SUPPORTER_SUSPENSION_END,
        PersonEvent.Event.SUPPORTER_END,
        PersonEvent.Event.DEATH,
    ]


def test_citizen_to_member__last_event_payment(date_gen, person, person_event_factory):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.MEMBERSHIP_APPLICATION,
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
    ]


def test_citizen_to_member__last_event_application(
    date_gen, person, person_event_factory
):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_PAIRED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.MEMBERSHIP_APPLICATION,
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
    ]


def test_citizen_to_member__last_event_acceptation(
    date_gen, person, person_event_factory
):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.MEMBERSHIP_APPLICATION,
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_PAIRED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_ACCEPTED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
    ]


def test_citizen_to_member__rejected(date_gen, person, person_event_factory):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_REJECTED
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_REJECTED,
    ]


def test_supporter_to_member__last_event_payment(
    date_gen, person, person_event_factory
):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.MEMBERSHIP_APPLICATION,
    )
    assert has_status(person, Person.Status.SUPPORTER)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUPPORTER_END,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_END_BY_MEMBERSHIP,
    ).exists()
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.SUPPORTER_END,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
    ]


def test_supporter_to_member__last_event_application(
    date_gen, person, person_event_factory
):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_PAIRED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    event = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.MEMBERSHIP_APPLICATION,
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUPPORTER_END,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_END_BY_MEMBERSHIP,
    ).exists()
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.SUPPORTER_END,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
    ]


def test_supporter_to_member__last_event_acceptation(
    date_gen, person, person_event_factory
):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.MEMBERSHIP_APPLICATION,
    )
    assert has_status(person, Person.Status.SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_PAIRED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_ACCEPTED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUPPORTER_END,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_END_BY_MEMBERSHIP,
    ).exists()
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.SUPPORTER_END,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
    ]


def test_supporter_to_member__rejected(date_gen, person, person_event_factory):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_REJECTED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.MEMBERSHIP_REJECTED,
    ]


def test_member__end_by_request(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.MEMBERSHIP_END,
    ]


def test_member__former_supporter__end_by_request(
    date_gen, person, person_event_factory
):
    create_member_former_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.SUPPORTER_END,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.MEMBERSHIP_END,
    ]


def test_member__expulsed(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_EXPULSED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUPPORTER_BAN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_EXPULSED,
    ).exists()
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.MEMBERSHIP_BAN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_EXPULSED,
    ).exists()
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.MEMBERSHIP_END,
        PersonEvent.Event.MEMBERSHIP_EXPULSED,
        PersonEvent.Event.SUPPORTER_BAN,
        PersonEvent.Event.MEMBERSHIP_BAN,
    ]


def test_member__former_supporter__expulsed(date_gen, person, person_event_factory):
    create_member_former_supporter(person, person_event_factory, date_gen)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_EXPULSED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUPPORTER_BAN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_EXPULSED,
    ).exists()
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.MEMBERSHIP_BAN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_EXPULSED,
    ).exists()
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.SUPPORTER_BEGIN,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.SUPPORTER_END,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.MEMBERSHIP_END,
        PersonEvent.Event.MEMBERSHIP_EXPULSED,
        PersonEvent.Event.SUPPORTER_BAN,
        PersonEvent.Event.MEMBERSHIP_BAN,
    ]


def test_member__unverified_member_verification(date_gen, person, person_event_factory):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.MEMBERSHIP_APPLICATION,
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.MEMBER)
    assert not is_verified(person)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.MEMBER)
    assert is_verified(person)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
    ]


def test_member__suspended_late_payment(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_NOTIFICATION
    )
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_REMINDER
    )
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_PAYMENT
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUSPENSION_PAYMENT_END,
        date=event.date,
        person=person,
        note=NOTE_SUSPENSION_PAYMENT_END,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.PAYMENT_NOTIFICATION,
        PersonEvent.Event.PAYMENT_REMINDER,
        PersonEvent.Event.SUSPENSION_PAYMENT,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.SUSPENSION_PAYMENT_END,
    ]


def test_member__suspended(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_END
    )
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.SUSPENSION_BEGIN,
        PersonEvent.Event.SUSPENSION_END,
    ]


def test_member__suspended_and_ended(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.SUSPENSION_BEGIN,
        PersonEvent.Event.SUSPENSION_END,
        PersonEvent.Event.MEMBERSHIP_END,
    ]


def test_member__suspended_multiple_times(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_END
    )
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.SUSPENSION_BEGIN,
        PersonEvent.Event.SUSPENSION_BEGIN,
        PersonEvent.Event.SUSPENSION_END,
    ]


def test_member__suspended_concurrently_with_late_payment_1(
    date_gen, person, person_event_factory
):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_NOTIFICATION
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_REMINDER
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_PAYMENT
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_END
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUSPENSION_PAYMENT_END,
        date=event.date,
        person=person,
        note=NOTE_SUSPENSION_PAYMENT_END,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.SUSPENSION_BEGIN,
        PersonEvent.Event.PAYMENT_NOTIFICATION,
        PersonEvent.Event.PAYMENT_REMINDER,
        PersonEvent.Event.SUSPENSION_PAYMENT,
        PersonEvent.Event.SUSPENSION_END,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.SUSPENSION_PAYMENT_END,
    ]


def test_member__suspended_concurrently_with_late_payment_2(
    date_gen, person, person_event_factory
):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_NOTIFICATION
    )
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_REMINDER
    )
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_PAYMENT
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.SUSPENSION_PAYMENT_END,
        date=event.date,
        person=person,
        note=NOTE_SUSPENSION_PAYMENT_END,
    ).exists()
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_END
    )
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.PAYMENT_NOTIFICATION,
        PersonEvent.Event.PAYMENT_REMINDER,
        PersonEvent.Event.SUSPENSION_PAYMENT,
        PersonEvent.Event.SUSPENSION_BEGIN,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.SUSPENSION_PAYMENT_END,
        PersonEvent.Event.SUSPENSION_END,
    ]


def test_member__end_and_new_application__last_event_payment(
    date_gen, person, person_event_factory
):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.MEMBERSHIP_APPLICATION,
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.MEMBERSHIP_END,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
    ]


def test_member__end_and_new_application__last_event_application(
    date_gen, person, person_event_factory
):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_PAIRED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.MEMBERSHIP_APPLICATION,
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.MEMBERSHIP_END,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
    ]


def test_member__end_and_new_application__last_event_acceptations(
    date_gen, person, person_event_factory
):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.MEMBERSHIP_APPLICATION,
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_PAIRED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_ACCEPTED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.Event.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.MEMBERSHIP_END,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
    ]


def test_member__end_by_late_payment(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_NOTIFICATION
    )
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_REMINDER
    )
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_PAYMENT
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.PAYMENT_NOTIFICATION,
        PersonEvent.Event.PAYMENT_REMINDER,
        PersonEvent.Event.SUSPENSION_PAYMENT,
        PersonEvent.Event.MEMBERSHIP_END,
    ]


def test_member__death(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.DEATH
    )
    assert has_status(person, Person.Status.DEAD)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.MEMBERSHIP_END,
        PersonEvent.Event.DEATH,
    ]


def test_member__suspended_death(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.DEATH
    )
    assert has_status(person, Person.Status.DEAD)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.SUSPENSION_BEGIN,
        PersonEvent.Event.SUSPENSION_END,
        PersonEvent.Event.MEMBERSHIP_END,
        PersonEvent.Event.DEATH,
    ]


def test_guest_member__begin(date_gen, person, person_event_factory, guest_team):
    create_member(person, person_event_factory, date_gen)

    person.guest_team = guest_team
    person.save()
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert has_status(person, Person.Status.MEMBER)
    person.refresh_from_db(fields=["guest_team"])
    assert person.is_guest_member

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    ]


def test_guest_member__end(date_gen, person, person_event_factory, guest_team):
    create_member(person, person_event_factory, date_gen)

    person.guest_team = guest_team
    person.save()
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert has_status(person, Person.Status.MEMBER)
    person.refresh_from_db(fields=["guest_team"])
    assert person.is_guest_member

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.GUEST_MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.MEMBER)
    person.refresh_from_db(fields=["guest_team"])
    assert person.guest_team is None
    assert not person.is_guest_member

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
        PersonEvent.Event.GUEST_MEMBERSHIP_END,
    ]


def test_guest_member__membership_end(
    date_gen, person, person_event_factory, guest_team
):
    create_member(person, person_event_factory, date_gen)

    person.guest_team = guest_team
    person.save()
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert has_status(person, Person.Status.MEMBER)
    person.refresh_from_db(fields=["guest_team"])
    assert person.is_guest_member

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)
    person.refresh_from_db(fields=["guest_team"])
    assert person.guest_team is None
    assert not person.is_guest_member

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
        PersonEvent.Event.MEMBERSHIP_END,
    ]


def test_guest_member__expulsed(date_gen, person, person_event_factory, guest_team):
    create_member(person, person_event_factory, date_gen)

    person.guest_team = guest_team
    person.save()
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert has_status(person, Person.Status.MEMBER)
    person.refresh_from_db(fields=["guest_team"])
    assert person.is_guest_member

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_EXPULSED
    )
    assert has_status(person, Person.Status.PERSON)
    person.refresh_from_db(fields=["guest_team"])
    assert person.guest_team is None
    assert not person.is_guest_member

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.MEMBERSHIP_BEGIN,
        PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
        PersonEvent.Event.MEMBERSHIP_END,
        PersonEvent.Event.MEMBERSHIP_EXPULSED,
        PersonEvent.Event.SUPPORTER_BAN,
        PersonEvent.Event.MEMBERSHIP_BAN,
    ]
