"""
Tests of model people.PersonEvent
"""

from datetime import date

import pytest

from ..models import Person, PersonEvent

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def person_events_side_effects_mock(mocker):
    mocker.patch("people.models.process_team_membership")
    mocker.patch("people.models.send_person_event_notifications")


@pytest.fixture
def state():
    """Fixtura vracející defaultní state osoby."""
    return {
        "status": Person.Status.PERSON,
        "is_verified": False,
        "is_membership_banned": False,
        "is_supporter_banned": False,
        "valid_supporter_acceptation": False,
        "valid_membership_acceptation": False,
        "valid_membership_application": False,
        "valid_payment": False,
        "is_former_supporter": False,
        "active_suspension_payment": False,
        "active_suspension_other": False,
        "can_be_contacted": True,
        "is_guest_member": False,
    }


@pytest.mark.parametrize(
    "status, event",
    [
        # NOTE: jen pár namátkových příkladů, je tam moc kombinací
        (Person.Status.MEMBER, PersonEvent.SUPPORTER_APPLIED),
        (Person.Status.PERSON, PersonEvent.PAYMENT_REMINDER),
        (Person.Status.MEMBER, PersonEvent.SUSPENSION_END),
        (Person.Status.DEAD, PersonEvent.MEMBERSHIP_APPLIED),
    ],
)
def test_unexpected_event(person_factory, person_event_factory, status, event):
    person = person_factory(status=status)
    with pytest.raises(ValueError) as excinfo:
        person_event_factory(person=person, event=event)

    msg = "Nepovolená událost '{}' pro osobu ID '{}' se statusem '{}'".format(
        next(val for key, val in PersonEvent.EVENT_CHOICES if key == event),
        person.id,
        status.label,
    )
    assert str(excinfo.value) == msg


def test_unexpected_event__allow_update(person, person_event_factory):
    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    person.state = Person.Status.MEMBER
    person.save()
    event.note = "just a test"
    try:
        event.save()
    except ValueError:
        pytest.fail("Unexpected ValueError on PersonEvent update.")


def test_no_side_effects_on_update(mocker, person_wht, person_event_factory):
    m1 = mocker.patch.object(PersonEvent, "_process_person_changes")
    m2 = mocker.patch.object(PersonEvent, "_process_auto_events")
    m3 = mocker.patch("people.models.process_team_membership")
    m4 = mocker.patch("people.models.send_person_event_notifications")
    event = person_event_factory(person=person_wht, event=PersonEvent.MEMBERSHIP_BEGIN)
    # calls on add
    m1.assert_called_once()
    m2.assert_called_once()
    m3.assert_called_once()
    m4.assert_called_once()
    event.save()
    # no more calls on update
    m1.assert_called_once()
    m2.assert_called_once()
    m3.assert_called_once()
    m4.assert_called_once()


def test_guest_membership_begin_missing_guest_team(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.Status.MEMBER, guest_team=None)
    with pytest.raises(ValueError):
        person_event_factory(person=person, event=PersonEvent.GUEST_MEMBERSHIP_BEGIN)


def test_get_events_list(person_factory, person_event_factory):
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
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
    ]
    assert PersonEvent.get_events_list(person) == expected


def test_get_events_list__ordering(person, person_event_factory):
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
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.MEMBERSHIP_APPLIED,
    ]
    assert PersonEvent.get_events_list(person) == expected


def test_determine_state__events_without_effect(state):
    events = [
        PersonEvent.PAYMENT_REMINDER,
        PersonEvent.PAYMENT_NOTIFICATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.REGISTRATION,
    ]
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.VERIFICATION_DONE,
            ],
            {"is_verified": True},
        ),
        (
            [
                PersonEvent.VERIFICATION_DONE,
                PersonEvent.VERIFICATION_CANCELLED,
            ],
            {"is_verified": False},
        ),
        (
            [
                PersonEvent.VERIFICATION_DONE,
                PersonEvent.VERIFICATION_CANCELLED,
                PersonEvent.VERIFICATION_DONE,
            ],
            {"is_verified": True},
        ),
    ],
)
def test_determine_state__verification(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
            ],
            {"status": Person.Status.MEMBER},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_END,
            ],
            {"status": Person.Status.PERSON},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_END,
                PersonEvent.MEMBERSHIP_BEGIN,
            ],
            {"status": Person.Status.MEMBER},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_END,
            ],
            {"status": Person.Status.PERSON, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_END_UNVERIFIED,
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_END,
            ],
            {"status": Person.Status.PERSON},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_END,
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_END,
            ],
            {"status": Person.Status.PERSON},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_EXPULSED,
            ],
            {"status": Person.Status.PERSON},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_EXPULSED,
            ],
            {"status": Person.Status.PERSON, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BAN,
            ],
            {"is_membership_banned": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BAN,
                PersonEvent.MEMBERSHIP_BAN_END,
            ],
            {"is_membership_banned": False},
        ),
    ],
)
def test_determine_state__membership(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
            ],
            {"status": Person.Status.SUPPORTER, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_END_UNVERIFIED,
            ],
            {"status": Person.Status.PERSON, "is_former_supporter": False},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_END,
            ],
            {"status": Person.Status.PERSON, "is_former_supporter": False},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_END_UNVERIFIED,
                PersonEvent.SUPPORTER_BEGIN,
            ],
            {"status": Person.Status.SUPPORTER, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_END,
                PersonEvent.SUPPORTER_BEGIN,
            ],
            {"status": Person.Status.SUPPORTER, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_BAN,
            ],
            {"is_supporter_banned": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_BAN,
                PersonEvent.SUPPORTER_BAN_END,
            ],
            {"is_supporter_banned": False},
        ),
    ],
)
def test_determine_state__supporter(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_BEGIN,
            ],
            {"status": Person.Status.SUSPENDED_MEMBER, "active_suspension_other": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
            ],
            {
                "status": Person.Status.SUSPENDED_MEMBER,
                "active_suspension_payment": True,
            },
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_BEGIN,
                PersonEvent.SUSPENSION_END,
            ],
            {"status": Person.Status.MEMBER},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
                PersonEvent.SUSPENSION_PAYMENT_END,
            ],
            {"status": Person.Status.MEMBER},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
                PersonEvent.SUSPENSION_END,
            ],
            {
                "status": Person.Status.SUSPENDED_MEMBER,
                "active_suspension_payment": True,
            },
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
                PersonEvent.SUSPENSION_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT_END,
            ],
            {"status": Person.Status.SUSPENDED_MEMBER, "active_suspension_other": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
                PersonEvent.SUSPENSION_END,
                PersonEvent.SUSPENSION_PAYMENT_END,
            ],
            {"status": Person.Status.MEMBER},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
                PersonEvent.SUSPENSION_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT_END,
                PersonEvent.SUSPENSION_END,
            ],
            {"status": Person.Status.MEMBER},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
            ],
            {
                "status": Person.Status.SUSPENDED_MEMBER,
                "active_suspension_other": True,
                "active_suspension_payment": True,
            },
        ),
    ],
)
def test_determine_state__membership_suspension(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_SUSPENSION_BEGIN,
            ],
            {"status": Person.Status.SUSPENDED_SUPPORTER, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_SUSPENSION_BEGIN,
                PersonEvent.SUPPORTER_SUSPENSION_END,
            ],
            {"status": Person.Status.SUPPORTER, "is_former_supporter": True},
        ),
    ],
)
def test_determine_state__supporter_suspension(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [PersonEvent.DEATH],
            {"status": Person.Status.DEAD, "can_be_contacted": False},
        ),
    ],
)
def test_determine_state__death(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.SUPPORTER_ACCEPTED,
            ],
            {"valid_supporter_acceptation": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_ACCEPTED,
                PersonEvent.SUPPORTER_BEGIN,
            ],
            {
                "valid_supporter_acceptation": True,
                "is_former_supporter": True,
                "status": Person.Status.SUPPORTER,
            },
        ),
        (
            [
                PersonEvent.SUPPORTER_ACCEPTED,
                PersonEvent.SUPPORTER_END_UNVERIFIED,
            ],
            {"valid_supporter_acceptation": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_ACCEPTED,
                PersonEvent.SUPPORTER_END,
            ],
            {"valid_supporter_acceptation": False},
        ),
        (
            [
                PersonEvent.SUPPORTER_ACCEPTED,
                PersonEvent.SUPPORTER_BAN,
            ],
            {"valid_supporter_acceptation": False, "is_supporter_banned": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_ACCEPTED,
                PersonEvent.SUPPORTER_BAN,
                PersonEvent.SUPPORTER_BAN_END,
            ],
            {"valid_supporter_acceptation": False, "is_supporter_banned": False},
        ),
        (
            [
                PersonEvent.SUPPORTER_ACCEPTED,
                PersonEvent.SUPPORTER_BAN,
                PersonEvent.SUPPORTER_BAN_END,
                PersonEvent.SUPPORTER_ACCEPTED,
            ],
            {"valid_supporter_acceptation": True, "is_supporter_banned": False},
        ),
    ],
)
def test_determine_state__valid_supporter_acceptation(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.MEMBERSHIP_ACCEPTED,
            ],
            {"valid_membership_acceptation": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_ACCEPTED,
                PersonEvent.MEMBERSHIP_END,
            ],
            {"valid_membership_acceptation": False},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_ACCEPTED,
                PersonEvent.MEMBERSHIP_EXPULSED,
            ],
            {"valid_membership_acceptation": False},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_ACCEPTED,
                PersonEvent.MEMBERSHIP_BAN,
            ],
            {"valid_membership_acceptation": False, "is_membership_banned": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_ACCEPTED,
                PersonEvent.MEMBERSHIP_BAN,
                PersonEvent.MEMBERSHIP_BAN_END,
            ],
            {"valid_membership_acceptation": False, "is_membership_banned": False},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_ACCEPTED,
                PersonEvent.MEMBERSHIP_BAN,
                PersonEvent.MEMBERSHIP_BAN_END,
                PersonEvent.MEMBERSHIP_ACCEPTED,
            ],
            {"valid_membership_acceptation": True, "is_membership_banned": False},
        ),
    ],
)
def test_determine_state__valid_membership_acceptation(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.MEMBERSHIP_APPLICATION,
            ],
            {"valid_membership_application": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_APPLICATION,
                PersonEvent.MEMBERSHIP_END,
            ],
            {"valid_membership_application": False},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_APPLICATION,
                PersonEvent.MEMBERSHIP_EXPULSED,
            ],
            {"valid_membership_application": False},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_APPLICATION,
                PersonEvent.MEMBERSHIP_BAN,
            ],
            {"valid_membership_application": False, "is_membership_banned": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_APPLICATION,
                PersonEvent.MEMBERSHIP_BAN,
                PersonEvent.MEMBERSHIP_BAN_END,
            ],
            {"valid_membership_application": False, "is_membership_banned": False},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_APPLICATION,
                PersonEvent.MEMBERSHIP_BAN,
                PersonEvent.MEMBERSHIP_BAN_END,
                PersonEvent.MEMBERSHIP_APPLICATION,
            ],
            {"valid_membership_application": True, "is_membership_banned": False},
        ),
    ],
)
def test_determine_state__valid_membership_application(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        ([PersonEvent.PAYMENT_PAIRED], {"valid_payment": True}),
        (
            [PersonEvent.PAYMENT_PAIRED, PersonEvent.MEMBERSHIP_END],
            {"valid_payment": False},
        ),
        (
            [PersonEvent.PAYMENT_PAIRED, PersonEvent.MEMBERSHIP_EXPULSED],
            {"valid_payment": False},
        ),
    ],
)
def test_determine_state__valid_payment(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [PersonEvent.GUEST_MEMBERSHIP_BEGIN],
            {"is_guest_member": True},
        ),
        (
            [PersonEvent.GUEST_MEMBERSHIP_BEGIN, PersonEvent.GUEST_MEMBERSHIP_END],
            {"is_guest_member": False},
        ),
        (
            [PersonEvent.GUEST_MEMBERSHIP_BEGIN, PersonEvent.MEMBERSHIP_END],
            {"is_guest_member": False},
        ),
        (
            [PersonEvent.GUEST_MEMBERSHIP_BEGIN, PersonEvent.DEATH],
            {
                "is_guest_member": False,
                "status": Person.Status.DEAD,
                "can_be_contacted": False,
            },
        ),
    ],
)
def test_determine_state__guest_membership(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


def test_person_changes__verification(person_factory, person_event_factory):
    person = person_factory(is_verified=False)
    person_event_factory(person=person, event=PersonEvent.VERIFICATION_DONE)
    person.refresh_from_db(fields=["is_verified"])
    assert person.is_verified is True


def test_person_changes__verification_cancelled(person_factory, person_event_factory):
    person = person_factory(is_verified=True)
    person_event_factory(person=person, event=PersonEvent.VERIFICATION_CANCELLED)
    person.refresh_from_db(fields=["is_verified"])
    assert person.is_verified is False


def test_person_changes__supporter_begin(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.PERSON)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUPPORTER


def test_person_changes__supporter_end_unverified(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.SUPPORTER)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_END_UNVERIFIED)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.PERSON


def test_person_changes__supporter_end(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.SUPPORTER)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.PERSON


def test_person_changes__supporter_ban(person_factory, person_event_factory):
    person = person_factory(is_supporter_banned=False)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_BAN)
    person.refresh_from_db(fields=["is_supporter_banned"])
    assert person.is_supporter_banned is True


def test_person_changes__supporter_ban_end(person, person_event_factory, date_gen):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BAN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BAN_END
    )
    person.refresh_from_db(fields=["is_supporter_banned"])
    assert person.is_supporter_banned is False


def test_person_changes__supporter_suspension_begin(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.Status.SUPPORTER)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUSPENDED_SUPPORTER


def test_person_changes__supporter_suspension_end(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.SUSPENDED_SUPPORTER)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_SUSPENSION_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUPPORTER


def test_person_changes__membership_begin(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.PERSON)
    person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.MEMBER


def test_person_changes__membership_end__former_citizen(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.Status.MEMBER)
    person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.PERSON


def test_person_changes__membership_end__former_supporter(
    person_factory, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON)
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_END
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.PERSON


def test_person_changes__membership_ban(person_factory, person_event_factory):
    person = person_factory(is_membership_banned=False)
    person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BAN)
    person.refresh_from_db(fields=["is_membership_banned"])
    assert person.is_membership_banned is True


def test_person_changes__membership_ban_end(person, person_event_factory, date_gen):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BAN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BAN_END
    )
    person.refresh_from_db(fields=["is_membership_banned"])
    assert person.is_membership_banned is False


def test_person_changes__suspension_begin(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.MEMBER)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_BEGIN)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUSPENDED_MEMBER


def test_person_changes__suspension_payment(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.MEMBER)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_PAYMENT)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUSPENDED_MEMBER


def test_person_changes__suspension_end(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.SUSPENDED_MEMBER)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.MEMBER


def test_person_changes__suspension_end__with_payment_suspension(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.Status.SUSPENDED_MEMBER)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_PAYMENT)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUSPENDED_MEMBER


def test_person_changes__suspension_payment_end(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.SUSPENDED_MEMBER)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_PAYMENT_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.MEMBER


def test_person_changes__suspension_payment_end__with_other_suspesnion(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.Status.SUSPENDED_MEMBER)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_BEGIN)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_PAYMENT_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUSPENDED_MEMBER


def test_person_changes__membership_expulsed(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.MEMBER)
    person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_EXPULSED)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.PERSON


def test_person_changes__death(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.PERSON)
    person_event_factory(person=person, event=PersonEvent.DEATH)
    person.refresh_from_db(fields=["status", "can_be_contacted"])
    assert person.status == Person.Status.DEAD
    assert person.can_be_contacted is False


def test_person_changes__can_be_contacted__persists_false(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, can_be_contacted=False)
    assert person.can_be_contacted is False
    # test with any but DEATH event
    person_event_factory(person=person, event=PersonEvent.REGISTRATION)
    person.refresh_from_db(fields=["can_be_contacted"])
    assert person.can_be_contacted is False


def test_person_changes__membership_begin__set_payment_date(
    person_factory, person_event_factory
):
    person = person_factory(
        status=Person.Status.PERSON,
        last_payment=date(2000, 1, 1),
        next_payment=date(2001, 1, 1),
    )
    person_event_factory(
        person=person, event=PersonEvent.MEMBERSHIP_BEGIN, date=date(2000, 1, 5)
    )
    person.refresh_from_db(fields=["last_payment", "next_payment"])
    assert person.last_payment == date(2000, 1, 1)
    assert person.next_payment == date(2001, 1, 5)


def test_person_changes__membership_end__reset_payment_date(
    person_factory, person_event_factory
):
    person = person_factory(
        status=Person.Status.MEMBER,
        last_payment=date(2000, 1, 1),
        next_payment=date(2001, 1, 1),
    )
    person_event_factory(
        person=person, event=PersonEvent.MEMBERSHIP_END, date=date(2000, 5, 6)
    )
    person.refresh_from_db(fields=["last_payment", "next_payment"])
    assert person.last_payment is None
    assert person.next_payment is None


def test_person_changes__membership_expulsed__reset_payment_date(
    person_factory, person_event_factory
):
    person = person_factory(
        status=Person.Status.MEMBER,
        last_payment=date(2000, 1, 1),
        next_payment=date(2001, 1, 1),
    )
    person_event_factory(
        person=person, event=PersonEvent.MEMBERSHIP_EXPULSED, date=date(2000, 7, 7)
    )
    person.refresh_from_db(fields=["last_payment", "next_payment"])
    assert person.last_payment is None
    assert person.next_payment is None


def test_person_changes__guest_membership_begin(
    person_factory, person_event_factory, guest_team
):
    person = person_factory(status=Person.Status.MEMBER, guest_team=guest_team)
    person_event_factory(person=person, event=PersonEvent.GUEST_MEMBERSHIP_BEGIN)
    person.refresh_from_db(fields=["guest_team"])
    assert person.is_guest_member
    assert person.guest_team == guest_team


@pytest.mark.parametrize(
    "event",
    [
        PersonEvent.GUEST_MEMBERSHIP_END,
        PersonEvent.MEMBERSHIP_END,
        PersonEvent.MEMBERSHIP_EXPULSED,
        PersonEvent.DEATH,
    ],
)
def test_person_changes__guest_membership__ending_events(
    person_factory, person_event_factory, guest_team, date_gen, event
):
    person = person_factory(status=Person.Status.PERSON)
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    person.guest_team = guest_team
    person.save()
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.GUEST_MEMBERSHIP_BEGIN
    )
    person.refresh_from_db(fields=["guest_team"])
    assert person.is_guest_member
    assert person.guest_team == guest_team
    person_event_factory(person=person, date=next(date_gen), event=event)
    person.refresh_from_db(fields=["guest_team"])
    assert not person.is_guest_member
    assert person.guest_team is None
