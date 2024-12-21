"""
Tests of model people.PersonEvent
"""

from datetime import date

import pytest

from ..models import Person, PersonEvent

pytestmark = pytest.mark.django_db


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
        "contact_by_koks": True,
        "contact_for_donations": True,
        "is_guest_member": False,
    }


@pytest.mark.parametrize(
    "status, event",
    [
        # NOTE: jen pár namátkových příkladů, je tam moc kombinací
        (Person.Status.MEMBER, PersonEvent.Event.SUPPORTER_APPLIED),
        (Person.Status.PERSON, PersonEvent.Event.PAYMENT_REMINDER),
        (Person.Status.MEMBER, PersonEvent.Event.SUSPENSION_END),
        (Person.Status.DEAD, PersonEvent.Event.MEMBERSHIP_APPLIED),
    ],
)
def test_unexpected_event(person_factory, person_event_factory, status, event):
    person = person_factory(status=status)
    with pytest.raises(ValueError) as excinfo:
        person_event_factory(person=person, event=event)

    msg = "Nepovolená událost '{}' pro osobu ID '{}' se statusem '{}'".format(
        event.label, person.id, status.label
    )
    assert str(excinfo.value) == msg


def test_unexpected_event__allow_update(person, person_event_factory):
    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person.state = Person.Status.MEMBER
    person.save()
    event.note = "just a test"
    try:
        event.save()
    except ValueError:
        pytest.fail("Unexpected ValueError on PersonEvent update.")


def test_no_side_effects_on_update(mocker, person_wht, person_event_factory):
    m1 = mocker.patch.object(PersonEvent, "_process_before_auto_events")
    m2 = mocker.patch.object(PersonEvent, "_process_person_changes")
    m3 = mocker.patch.object(PersonEvent, "_process_after_auto_events")
    m4 = mocker.patch("people.models.person_event.process_team_membership")
    m5 = mocker.patch("people.models.person_event.send_person_event_notifications")
    m6 = mocker.patch("people.models.person_event.process_email_account")
    event = person_event_factory(
        person=person_wht, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    # calls on add
    m1.assert_called_once()
    m2.assert_called_once()
    m3.assert_called_once()
    m4.assert_called_once()
    m5.assert_called_once()
    m6.assert_called_once()
    event.save()
    # no more calls on update
    m1.assert_called_once()
    m2.assert_called_once()
    m3.assert_called_once()
    m4.assert_called_once()
    m5.assert_called_once()
    m6.assert_called_once()


def test_guest_membership_begin_missing_guest_team(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.Status.MEMBER, guest_team=None)
    with pytest.raises(ValueError):
        person_event_factory(
            person=person, event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN
        )


def test_get_events_list(person_factory, person_event_factory):
    person = person_factory()
    another = person_factory()

    person_event_factory(
        person=person, date=date(2020, 1, 1), event=PersonEvent.Event.REGISTRATION
    )
    person_event_factory(
        person=another,
        date=date(2020, 1, 2),
        event=PersonEvent.Event.MEMBERSHIP_APPLIED,
    )
    person_event_factory(
        person=person, date=date(2020, 1, 3), event=PersonEvent.Event.SUPPORTER_APPLIED
    )

    expected = [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
    ]
    assert PersonEvent.get_events_list(person) == expected


def test_get_events_list__ordering(person, person_event_factory):
    person_event_factory(
        person=person, date=date(2020, 1, 1), event=PersonEvent.Event.REGISTRATION
    )
    person_event_factory(
        person=person, date=date(2020, 1, 2), event=PersonEvent.Event.MEMBERSHIP_APPLIED
    )
    person_event_factory(
        person=person, date=date(2020, 1, 1), event=PersonEvent.Event.SUPPORTER_APPLIED
    )

    expected = [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
    ]
    assert PersonEvent.get_events_list(person) == expected


def test_determine_state__events_without_effect(state):
    events = [
        PersonEvent.Event.PAYMENT_REMINDER,
        PersonEvent.Event.PAYMENT_NOTIFICATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.REGISTRATION,
    ]
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.Event.VERIFICATION_DONE,
            ],
            {"is_verified": True},
        ),
        (
            [
                PersonEvent.Event.VERIFICATION_DONE,
                PersonEvent.Event.VERIFICATION_CANCELLED,
            ],
            {"is_verified": False},
        ),
        (
            [
                PersonEvent.Event.VERIFICATION_DONE,
                PersonEvent.Event.VERIFICATION_CANCELLED,
                PersonEvent.Event.VERIFICATION_DONE,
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
                PersonEvent.Event.MEMBERSHIP_BEGIN,
            ],
            {"status": Person.Status.MEMBER},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.MEMBERSHIP_END,
            ],
            {"status": Person.Status.PERSON},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.MEMBERSHIP_END,
                PersonEvent.Event.MEMBERSHIP_BEGIN,
            ],
            {"status": Person.Status.MEMBER},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_BEGIN,
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.MEMBERSHIP_END,
            ],
            {"status": Person.Status.PERSON, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_BEGIN,
                PersonEvent.Event.SUPPORTER_END_UNVERIFIED,
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.MEMBERSHIP_END,
            ],
            {"status": Person.Status.PERSON},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_BEGIN,
                PersonEvent.Event.SUPPORTER_END,
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.MEMBERSHIP_END,
            ],
            {"status": Person.Status.PERSON},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.MEMBERSHIP_EXPULSED,
            ],
            {"status": Person.Status.PERSON},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_BEGIN,
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.MEMBERSHIP_EXPULSED,
            ],
            {"status": Person.Status.PERSON, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_BAN,
            ],
            {"is_membership_banned": True},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_BAN,
                PersonEvent.Event.MEMBERSHIP_BAN_END,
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
                PersonEvent.Event.SUPPORTER_BEGIN,
            ],
            {"status": Person.Status.SUPPORTER, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_BEGIN,
                PersonEvent.Event.SUPPORTER_END_UNVERIFIED,
            ],
            {"status": Person.Status.PERSON, "is_former_supporter": False},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_BEGIN,
                PersonEvent.Event.SUPPORTER_END,
            ],
            {"status": Person.Status.PERSON, "is_former_supporter": False},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_BEGIN,
                PersonEvent.Event.SUPPORTER_END_UNVERIFIED,
                PersonEvent.Event.SUPPORTER_BEGIN,
            ],
            {"status": Person.Status.SUPPORTER, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_BEGIN,
                PersonEvent.Event.SUPPORTER_END,
                PersonEvent.Event.SUPPORTER_BEGIN,
            ],
            {"status": Person.Status.SUPPORTER, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_BAN,
            ],
            {"is_supporter_banned": True},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_BAN,
                PersonEvent.Event.SUPPORTER_BAN_END,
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
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.SUSPENSION_BEGIN,
            ],
            {"status": Person.Status.SUSPENDED_MEMBER, "active_suspension_other": True},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.SUSPENSION_PAYMENT,
            ],
            {
                "status": Person.Status.SUSPENDED_MEMBER,
                "active_suspension_payment": True,
            },
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.SUSPENSION_BEGIN,
                PersonEvent.Event.SUSPENSION_END,
            ],
            {"status": Person.Status.MEMBER},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.SUSPENSION_PAYMENT,
                PersonEvent.Event.SUSPENSION_PAYMENT_END,
            ],
            {"status": Person.Status.MEMBER},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.SUSPENSION_BEGIN,
                PersonEvent.Event.SUSPENSION_PAYMENT,
                PersonEvent.Event.SUSPENSION_END,
            ],
            {
                "status": Person.Status.SUSPENDED_MEMBER,
                "active_suspension_payment": True,
            },
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.SUSPENSION_PAYMENT,
                PersonEvent.Event.SUSPENSION_BEGIN,
                PersonEvent.Event.SUSPENSION_PAYMENT_END,
            ],
            {"status": Person.Status.SUSPENDED_MEMBER, "active_suspension_other": True},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.SUSPENSION_BEGIN,
                PersonEvent.Event.SUSPENSION_PAYMENT,
                PersonEvent.Event.SUSPENSION_END,
                PersonEvent.Event.SUSPENSION_PAYMENT_END,
            ],
            {"status": Person.Status.MEMBER},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.SUSPENSION_PAYMENT,
                PersonEvent.Event.SUSPENSION_BEGIN,
                PersonEvent.Event.SUSPENSION_PAYMENT_END,
                PersonEvent.Event.SUSPENSION_END,
            ],
            {"status": Person.Status.MEMBER},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_BEGIN,
                PersonEvent.Event.SUSPENSION_BEGIN,
                PersonEvent.Event.SUSPENSION_PAYMENT,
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
                PersonEvent.Event.SUPPORTER_BEGIN,
                PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
            ],
            {"status": Person.Status.SUSPENDED_SUPPORTER, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_BEGIN,
                PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
                PersonEvent.Event.SUPPORTER_SUSPENSION_END,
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
            [PersonEvent.Event.DEATH],
            {
                "status": Person.Status.DEAD,
                "contact_by_koks": False,
                "contact_for_donations": False,
            },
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
                PersonEvent.Event.SUPPORTER_ACCEPTED,
            ],
            {"valid_supporter_acceptation": True},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_ACCEPTED,
                PersonEvent.Event.SUPPORTER_BEGIN,
            ],
            {
                "valid_supporter_acceptation": True,
                "is_former_supporter": True,
                "status": Person.Status.SUPPORTER,
            },
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_ACCEPTED,
                PersonEvent.Event.SUPPORTER_END_UNVERIFIED,
            ],
            {"valid_supporter_acceptation": True},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_ACCEPTED,
                PersonEvent.Event.SUPPORTER_END,
            ],
            {"valid_supporter_acceptation": False},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_ACCEPTED,
                PersonEvent.Event.SUPPORTER_BAN,
            ],
            {"valid_supporter_acceptation": False, "is_supporter_banned": True},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_ACCEPTED,
                PersonEvent.Event.SUPPORTER_BAN,
                PersonEvent.Event.SUPPORTER_BAN_END,
            ],
            {"valid_supporter_acceptation": False, "is_supporter_banned": False},
        ),
        (
            [
                PersonEvent.Event.SUPPORTER_ACCEPTED,
                PersonEvent.Event.SUPPORTER_BAN,
                PersonEvent.Event.SUPPORTER_BAN_END,
                PersonEvent.Event.SUPPORTER_ACCEPTED,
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
                PersonEvent.Event.MEMBERSHIP_ACCEPTED,
            ],
            {"valid_membership_acceptation": True},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_ACCEPTED,
                PersonEvent.Event.MEMBERSHIP_END,
            ],
            {"valid_membership_acceptation": False},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_ACCEPTED,
                PersonEvent.Event.MEMBERSHIP_EXPULSED,
            ],
            {"valid_membership_acceptation": False},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_ACCEPTED,
                PersonEvent.Event.MEMBERSHIP_BAN,
            ],
            {"valid_membership_acceptation": False, "is_membership_banned": True},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_ACCEPTED,
                PersonEvent.Event.MEMBERSHIP_BAN,
                PersonEvent.Event.MEMBERSHIP_BAN_END,
            ],
            {"valid_membership_acceptation": False, "is_membership_banned": False},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_ACCEPTED,
                PersonEvent.Event.MEMBERSHIP_BAN,
                PersonEvent.Event.MEMBERSHIP_BAN_END,
                PersonEvent.Event.MEMBERSHIP_ACCEPTED,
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
                PersonEvent.Event.MEMBERSHIP_APPLICATION,
            ],
            {"valid_membership_application": True},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_APPLICATION,
                PersonEvent.Event.MEMBERSHIP_END,
            ],
            {"valid_membership_application": False},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_APPLICATION,
                PersonEvent.Event.MEMBERSHIP_EXPULSED,
            ],
            {"valid_membership_application": False},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_APPLICATION,
                PersonEvent.Event.MEMBERSHIP_BAN,
            ],
            {"valid_membership_application": False, "is_membership_banned": True},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_APPLICATION,
                PersonEvent.Event.MEMBERSHIP_BAN,
                PersonEvent.Event.MEMBERSHIP_BAN_END,
            ],
            {"valid_membership_application": False, "is_membership_banned": False},
        ),
        (
            [
                PersonEvent.Event.MEMBERSHIP_APPLICATION,
                PersonEvent.Event.MEMBERSHIP_BAN,
                PersonEvent.Event.MEMBERSHIP_BAN_END,
                PersonEvent.Event.MEMBERSHIP_APPLICATION,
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
        ([PersonEvent.Event.PAYMENT_PAIRED], {"valid_payment": True}),
        (
            [PersonEvent.Event.PAYMENT_PAIRED, PersonEvent.Event.MEMBERSHIP_END],
            {"valid_payment": False},
        ),
        (
            [PersonEvent.Event.PAYMENT_PAIRED, PersonEvent.Event.MEMBERSHIP_EXPULSED],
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
            [PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN],
            {"is_guest_member": True},
        ),
        (
            [
                PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
                PersonEvent.Event.GUEST_MEMBERSHIP_END,
            ],
            {"is_guest_member": False},
        ),
        (
            [
                PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
                PersonEvent.Event.MEMBERSHIP_END,
            ],
            {"is_guest_member": False},
        ),
        (
            [PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN, PersonEvent.Event.DEATH],
            {
                "is_guest_member": False,
                "status": Person.Status.DEAD,
                "contact_by_koks": False,
                "contact_for_donations": False,
            },
        ),
    ],
)
def test_determine_state__guest_membership(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


def test_person_changes__verification(person_factory, person_event_factory):
    person = person_factory(is_verified=False)
    person_event_factory(person=person, event=PersonEvent.Event.VERIFICATION_DONE)
    person.refresh_from_db(fields=["is_verified"])
    assert person.is_verified is True


def test_person_changes__verification_cancelled(person_factory, person_event_factory):
    person = person_factory(is_verified=True)
    person_event_factory(person=person, event=PersonEvent.Event.VERIFICATION_CANCELLED)
    person.refresh_from_db(fields=["is_verified"])
    assert person.is_verified is False


def test_person_changes__supporter_begin(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.PERSON)
    person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUPPORTER


def test_person_changes__supporter_end_unverified(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.SUPPORTER)
    person_event_factory(
        person=person, event=PersonEvent.Event.SUPPORTER_END_UNVERIFIED
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.PERSON


def test_person_changes__supporter_end(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.SUPPORTER)
    person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.PERSON


def test_person_changes__supporter_ban(person_factory, person_event_factory):
    person = person_factory(is_supporter_banned=False)
    person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BAN)
    person.refresh_from_db(fields=["is_supporter_banned"])
    assert person.is_supporter_banned is True


def test_person_changes__supporter_ban_end(person, person_event_factory, date_gen):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BAN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BAN_END
    )
    person.refresh_from_db(fields=["is_supporter_banned"])
    assert person.is_supporter_banned is False


def test_person_changes__supporter_suspension_begin(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.Status.SUPPORTER)
    person_event_factory(
        person=person, event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUSPENDED_SUPPORTER


def test_person_changes__supporter_suspension_end(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.SUSPENDED_SUPPORTER)
    person_event_factory(
        person=person, event=PersonEvent.Event.SUPPORTER_SUSPENSION_END
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUPPORTER


def test_person_changes__membership_begin(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.PERSON)
    person_event_factory(person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.MEMBER


def test_person_changes__membership_end__former_citizen(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.Status.MEMBER)
    person_event_factory(person=person, event=PersonEvent.Event.MEMBERSHIP_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.PERSON


def test_person_changes__membership_end__former_supporter(
    person_factory, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON)
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_END
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.PERSON


def test_person_changes__membership_ban(person_factory, person_event_factory):
    person = person_factory(is_membership_banned=False)
    person_event_factory(person=person, event=PersonEvent.Event.MEMBERSHIP_BAN)
    person.refresh_from_db(fields=["is_membership_banned"])
    assert person.is_membership_banned is True


def test_person_changes__membership_ban_end(person, person_event_factory, date_gen):
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BAN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BAN_END
    )
    person.refresh_from_db(fields=["is_membership_banned"])
    assert person.is_membership_banned is False


def test_person_changes__suspension_begin(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.MEMBER)
    person_event_factory(person=person, event=PersonEvent.Event.SUSPENSION_BEGIN)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUSPENDED_MEMBER


def test_person_changes__suspension_payment(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.MEMBER)
    person_event_factory(person=person, event=PersonEvent.Event.SUSPENSION_PAYMENT)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUSPENDED_MEMBER


def test_person_changes__suspension_end(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.SUSPENDED_MEMBER)
    person_event_factory(person=person, event=PersonEvent.Event.SUSPENSION_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.MEMBER


def test_person_changes__suspension_end__with_payment_suspension(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.Status.SUSPENDED_MEMBER)
    person_event_factory(person=person, event=PersonEvent.Event.SUSPENSION_PAYMENT)
    person_event_factory(person=person, event=PersonEvent.Event.SUSPENSION_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUSPENDED_MEMBER


def test_person_changes__suspension_payment_end(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.SUSPENDED_MEMBER)
    person_event_factory(person=person, event=PersonEvent.Event.SUSPENSION_PAYMENT_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.MEMBER


def test_person_changes__suspension_payment_end__with_other_suspesnion(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.Status.SUSPENDED_MEMBER)
    person_event_factory(person=person, event=PersonEvent.Event.SUSPENSION_BEGIN)
    person_event_factory(person=person, event=PersonEvent.Event.SUSPENSION_PAYMENT_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.SUSPENDED_MEMBER


def test_person_changes__membership_expulsed(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.MEMBER)
    person_event_factory(person=person, event=PersonEvent.Event.MEMBERSHIP_EXPULSED)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.Status.PERSON


def test_person_changes__death(person_factory, person_event_factory):
    person = person_factory(
        status=Person.Status.PERSON, contact_by_koks=True, contact_for_donations=True
    )
    person_event_factory(person=person, event=PersonEvent.Event.DEATH)
    person.refresh_from_db(
        fields=["status", "contact_by_koks", "contact_for_donations"]
    )
    assert person.status == Person.Status.DEAD
    assert person.contact_by_koks is False
    assert person.contact_for_donations is False


@pytest.mark.parametrize("value", [True, False])
def test_person_changes__can_be_contacted__persists(
    person_factory, person_event_factory, value
):
    person = person_factory(
        status=Person.Status.PERSON, contact_by_koks=value, contact_for_donations=value
    )
    assert person.contact_by_koks is value
    assert person.contact_for_donations is value
    # test with any but DEATH event
    person_event_factory(person=person, event=PersonEvent.Event.REGISTRATION)
    person.refresh_from_db(fields=["contact_by_koks", "contact_for_donations"])
    assert person.contact_by_koks is value
    assert person.contact_for_donations is value


def test_person_changes__membership_begin__set_payment_date(
    person_factory, person_event_factory
):
    person = person_factory(
        status=Person.Status.PERSON,
        last_payment=date(2000, 1, 1),
        next_payment=date(2001, 1, 1),
    )
    person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN, date=date(2000, 1, 5)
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
        person=person, event=PersonEvent.Event.MEMBERSHIP_END, date=date(2000, 5, 6)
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
        person=person,
        event=PersonEvent.Event.MEMBERSHIP_EXPULSED,
        date=date(2000, 7, 7),
    )
    person.refresh_from_db(fields=["last_payment", "next_payment"])
    assert person.last_payment is None
    assert person.next_payment is None


def test_person_changes__guest_membership_begin(
    person_factory, person_event_factory, guest_team
):
    person = person_factory(status=Person.Status.MEMBER, guest_team=guest_team)
    person_event_factory(person=person, event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN)
    person.refresh_from_db(fields=["guest_team"])
    assert person.is_guest_member
    assert person.guest_team == guest_team


@pytest.mark.parametrize(
    "event",
    [
        PersonEvent.Event.GUEST_MEMBERSHIP_END,
        PersonEvent.Event.MEMBERSHIP_END,
        PersonEvent.Event.MEMBERSHIP_EXPULSED,
        PersonEvent.Event.DEATH,
    ],
)
def test_person_changes__guest_membership__ending_events(
    person_factory, person_event_factory, guest_team, date_gen, event
):
    person = person_factory(status=Person.Status.PERSON)
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person.guest_team = guest_team
    person.save()
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    person.refresh_from_db(fields=["guest_team"])
    assert person.is_guest_member
    assert person.guest_team == guest_team
    person_event_factory(person=person, date=next(date_gen), event=event)
    person.refresh_from_db(fields=["guest_team"])
    assert not person.is_guest_member
    assert person.guest_team is None


def test_person_changes__death(person_factory, person_event_factory):
    person = person_factory(status=Person.Status.PERSON, is_active=True)
    person_event_factory(
        person=person, event=PersonEvent.Event.DEATH, date=date(2000, 7, 7)
    )
    person.refresh_from_db(fields=["is_active"])
    assert person.is_active is False
