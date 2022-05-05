import pytest

from ..models import (
    NOTE_MEMBERSHIP_BEGIN,
    NOTE_MEMBERSHIP_EXPULSED,
    NOTE_SUPPORTER_BEGIN,
    NOTE_SUPPORTER_END_UNVERIFIED,
    NOTE_SUSPENSION_PAYMENT_END,
    Person,
    PersonEvent,
)
from .utils import create_member, create_member_former_supporter, create_supporter

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def person_events_side_effects_mock(mocker):
    mocker.patch("people.models.process_team_membership")
    mocker.patch("people.models.send_person_event_notifications")


def has_status(person, status):
    person.refresh_from_db(fields=["status"])
    return person.status == status


def is_verified(person):
    person.refresh_from_db(fields=["is_verified"])
    return person.is_verified


def test_verification_repeated_and_cancelled(date_gen, person, person_event_factory):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)
    assert not is_verified(person)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)
    assert not is_verified(person)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)
    assert is_verified(person)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)
    assert is_verified(person)  # stále ověřen

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)
    assert is_verified(person)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_CANCELLED
    )
    assert has_status(person, Person.Status.PERSON)
    assert not is_verified(person)  # ověření zrušeno

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)
    assert is_verified(person)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.VERIFICATION_CANCELLED,
        PersonEvent.VERIFICATION_DONE,
    ]


def test_citizen_to_supporter__not_verified__last_event_acceptation(
    date_gen, person, person_event_factory
):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_ACCEPTED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.SUPPORTER_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.SUPPORTER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.SUPPORTER_BEGIN,
    ]


def test_citizen_to_supporter__not_verified__last_event_verification(
    date_gen, person, person_event_factory
):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_ACCEPTED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.SUPPORTER_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.SUPPORTER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_BEGIN,
    ]


def test_citizen_to_supporter__already_verified(date_gen, person, person_event_factory):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_ACCEPTED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.SUPPORTER_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.SUPPORTER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.SUPPORTER_BEGIN,
    ]


def test_citizen_to_supporter__verification_cancelled(
    date_gen, person, person_event_factory
):
    create_supporter(person, person_event_factory, date_gen)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_CANCELLED
    )
    assert not is_verified(person)
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.SUPPORTER_END_UNVERIFIED,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_END_UNVERIFIED,
    ).exists()
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert is_verified(person)
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.SUPPORTER_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.SUPPORTER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.VERIFICATION_CANCELLED,
        PersonEvent.SUPPORTER_END_UNVERIFIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_BEGIN,
    ]


def test_supporter__end_requested_and_applied_again(
    date_gen, person, person_event_factory
):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_END
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_ACCEPTED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.SUPPORTER_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_SUPPORTER_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.SUPPORTER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.SUPPORTER_END,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.SUPPORTER_BEGIN,
    ]


def test_supporter__end_requested_and_new_verification(
    date_gen, person, person_event_factory
):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_END
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.SUPPORTER_END,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
    ]


def test_supporter__suspended_and_renewed(date_gen, person, person_event_factory):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_END
    )
    assert has_status(person, Person.Status.SUPPORTER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.SUPPORTER_SUSPENSION_BEGIN,
        PersonEvent.SUPPORTER_SUSPENSION_END,
    ]


def test_supporter__suspended_and_ended(date_gen, person, person_event_factory):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_END
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.SUPPORTER_SUSPENSION_BEGIN,
        PersonEvent.SUPPORTER_END,
    ]


def test_citizen_to_member__last_event_payment(date_gen, person, person_event_factory):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLICATION
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
    ]


def test_citizen_to_member__last_event_application(
    date_gen, person, person_event_factory
):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_PAIRED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLICATION
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.MEMBERSHIP_BEGIN,
    ]


def test_citizen_to_member__last_event_acceptation(
    date_gen, person, person_event_factory
):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLICATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_PAIRED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_ACCEPTED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_BEGIN,
    ]


def test_supporter_to_member__last_event_payment(
    date_gen, person, person_event_factory
):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLICATION
    )
    assert has_status(person, Person.Status.SUPPORTER)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
    ]


def test_supporter_to_member__last_event_application(
    date_gen, person, person_event_factory
):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_PAIRED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLICATION
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.MEMBERSHIP_BEGIN,
    ]


def test_supporter_to_member__last_event_acceptation(
    date_gen, person, person_event_factory
):
    create_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLICATION
    )
    assert has_status(person, Person.Status.SUPPORTER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_PAIRED
    )
    assert has_status(person, Person.Status.SUPPORTER)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_ACCEPTED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_BEGIN,
    ]


def test_member__end_by_request(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.MEMBERSHIP_END,
    ]


def test_member__former_supporter__end_by_request(
    date_gen, person, person_event_factory
):
    create_member_former_supporter(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.MEMBERSHIP_END,
    ]


def test_member__expulsed(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_EXPULSED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.SUPPORTER_BAN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_EXPULSED,
    ).exists()
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.MEMBERSHIP_BAN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_EXPULSED,
    ).exists()
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.MEMBERSHIP_EXPULSED,
        PersonEvent.SUPPORTER_BAN,
        PersonEvent.MEMBERSHIP_BAN,
    ]


def test_member__former_supporter__expulsed(date_gen, person, person_event_factory):
    create_member_former_supporter(person, person_event_factory, date_gen)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_EXPULSED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.SUPPORTER_BAN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_EXPULSED,
    ).exists()
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.MEMBERSHIP_BAN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_EXPULSED,
    ).exists()
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.SUPPORTER_BEGIN,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.MEMBERSHIP_EXPULSED,
        PersonEvent.SUPPORTER_BAN,
        PersonEvent.MEMBERSHIP_BAN,
    ]


def test_member__unverified_member_verification(date_gen, person, person_event_factory):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.REGISTRATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLICATION
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_APPLIED
    )
    assert has_status(person, Person.Status.MEMBER)
    assert not is_verified(person)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.VERIFICATION_DONE
    )
    assert has_status(person, Person.Status.MEMBER)
    assert is_verified(person)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
    ]


def test_member__suspended_late_payment(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_NOTIFICATION
    )
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_REMINDER
    )
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.SUSPENSION_PAYMENT_END,
        date=event.date,
        person=person,
        note=NOTE_SUSPENSION_PAYMENT_END,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.PAYMENT_NOTIFICATION,
        PersonEvent.PAYMENT_REMINDER,
        PersonEvent.SUSPENSION_PAYMENT,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.SUSPENSION_PAYMENT_END,
    ]


def test_member__suspended(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_END
    )
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.SUSPENSION_BEGIN,
        PersonEvent.SUSPENSION_END,
    ]


def test_member__suspended_multiple_times(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_END
    )
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.SUSPENSION_BEGIN,
        PersonEvent.SUSPENSION_BEGIN,
        PersonEvent.SUSPENSION_END,
    ]


def test_member__suspended_concurrently_with_late_payment_1(
    date_gen, person, person_event_factory
):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_NOTIFICATION
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_REMINDER
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_END
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.SUSPENSION_PAYMENT_END,
        date=event.date,
        person=person,
        note=NOTE_SUSPENSION_PAYMENT_END,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.SUSPENSION_BEGIN,
        PersonEvent.PAYMENT_NOTIFICATION,
        PersonEvent.PAYMENT_REMINDER,
        PersonEvent.SUSPENSION_PAYMENT,
        PersonEvent.SUSPENSION_END,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.SUSPENSION_PAYMENT_END,
    ]


def test_member__suspended_concurrently_with_late_payment_2(
    date_gen, person, person_event_factory
):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_NOTIFICATION
    )
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_REMINDER
    )
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.SUSPENSION_PAYMENT_END,
        date=event.date,
        person=person,
        note=NOTE_SUSPENSION_PAYMENT_END,
    ).exists()
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_END
    )
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.PAYMENT_NOTIFICATION,
        PersonEvent.PAYMENT_REMINDER,
        PersonEvent.SUSPENSION_PAYMENT,
        PersonEvent.SUSPENSION_BEGIN,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.SUSPENSION_PAYMENT_END,
        PersonEvent.SUSPENSION_END,
    ]


def test_member__end_and_new_application__last_event_payment(
    date_gen, person, person_event_factory
):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLICATION
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_PAIRED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.MEMBERSHIP_END,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
    ]


def test_member__end_and_new_application__last_event_application(
    date_gen, person, person_event_factory
):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_ACCEPTED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_PAIRED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLICATION
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.MEMBERSHIP_END,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.MEMBERSHIP_BEGIN,
    ]


def test_member__end_and_new_application__last_event_acceptations(
    date_gen, person, person_event_factory
):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_APPLICATION
    )
    assert has_status(person, Person.Status.PERSON)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_PAIRED
    )
    assert has_status(person, Person.Status.PERSON)

    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_ACCEPTED
    )
    assert PersonEvent.objects.filter(
        is_auto=True,
        event=PersonEvent.MEMBERSHIP_BEGIN,
        date=event.date,
        person=person,
        note=NOTE_MEMBERSHIP_BEGIN,
    ).exists()
    assert has_status(person, Person.Status.MEMBER)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.MEMBERSHIP_END,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_BEGIN,
    ]


def test_member__end_by_late_payment(date_gen, person, person_event_factory):
    create_member(person, person_event_factory, date_gen)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_NOTIFICATION
    )
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.PAYMENT_REMINDER
    )
    assert has_status(person, Person.Status.MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT
    )
    assert has_status(person, Person.Status.SUSPENDED_MEMBER)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.PAYMENT_NOTIFICATION,
        PersonEvent.PAYMENT_REMINDER,
        PersonEvent.SUSPENSION_PAYMENT,
        PersonEvent.MEMBERSHIP_END,
    ]


def test_guest_member__begin(date_gen, person, person_event_factory, guest_team):
    create_member(person, person_event_factory, date_gen)

    person.guest_team = guest_team
    person.save()
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.GUEST_MEMBERSHIP_BEGIN
    )
    assert has_status(person, Person.Status.MEMBER)
    person.refresh_from_db(fields=["guest_team"])
    assert person.is_guest_member

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.GUEST_MEMBERSHIP_BEGIN,
    ]


def test_guest_member__end(date_gen, person, person_event_factory, guest_team):
    create_member(person, person_event_factory, date_gen)

    person.guest_team = guest_team
    person.save()
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.GUEST_MEMBERSHIP_BEGIN
    )
    assert has_status(person, Person.Status.MEMBER)
    person.refresh_from_db(fields=["guest_team"])
    assert person.is_guest_member

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.GUEST_MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.MEMBER)
    person.refresh_from_db(fields=["guest_team"])
    assert person.guest_team is None
    assert not person.is_guest_member

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.GUEST_MEMBERSHIP_BEGIN,
        PersonEvent.GUEST_MEMBERSHIP_END,
    ]


def test_guest_member__membership_end(
    date_gen, person, person_event_factory, guest_team
):
    create_member(person, person_event_factory, date_gen)

    person.guest_team = guest_team
    person.save()
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.GUEST_MEMBERSHIP_BEGIN
    )
    assert has_status(person, Person.Status.MEMBER)
    person.refresh_from_db(fields=["guest_team"])
    assert person.is_guest_member

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_END
    )
    assert has_status(person, Person.Status.PERSON)
    person.refresh_from_db(fields=["guest_team"])
    assert person.guest_team is None
    assert not person.is_guest_member

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.GUEST_MEMBERSHIP_BEGIN,
        PersonEvent.MEMBERSHIP_END,
    ]


def test_guest_member__expulsed(date_gen, person, person_event_factory, guest_team):
    create_member(person, person_event_factory, date_gen)

    person.guest_team = guest_team
    person.save()
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.GUEST_MEMBERSHIP_BEGIN
    )
    assert has_status(person, Person.Status.MEMBER)
    person.refresh_from_db(fields=["guest_team"])
    assert person.is_guest_member

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_EXPULSED
    )
    assert has_status(person, Person.Status.PERSON)
    person.refresh_from_db(fields=["guest_team"])
    assert person.guest_team is None
    assert not person.is_guest_member

    assert PersonEvent.get_events_list(person) == [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.MEMBERSHIP_BEGIN,
        PersonEvent.GUEST_MEMBERSHIP_BEGIN,
        PersonEvent.MEMBERSHIP_EXPULSED,
        PersonEvent.SUPPORTER_BAN,
        PersonEvent.MEMBERSHIP_BAN,
    ]
