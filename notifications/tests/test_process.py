from datetime import date, datetime, timezone

import pytest
from django.conf import settings

from people.models import PersonEvent
from people.tests.utils import create_member, create_suspended_member_by_payment

from ..models import EmailTemplate, Notification
from ..process import (
    resend_notifications,
    send_membership_begin_email,
    send_payment_notification_email,
    send_payment_reminder_email,
    send_payment_repeated_email,
    send_person_event_notifications,
    send_supporter_begin_email,
    send_suspension_payment_email,
    send_suspension_payment_end_email,
    send_username_changed_email,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def person_events_side_effects_mock(mocker):
    mocker.patch("people.models.person_event.process_email_account")
    mocker.patch("people.models.person_event.process_team_membership")
    mocker.patch("people.models.person_event.send_person_event_notifications")


@pytest.fixture
def membership_begin_email_template(email_template_factory):
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    """
    return email_template_factory(type=EmailTemplate.Type.MEMBERSHIP_BEGIN, body=body)


@pytest.fixture
def supporter_begin_email_template(email_template_factory):
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    """
    return email_template_factory(type=EmailTemplate.Type.SUPPORTER_BEGIN, body=body)


@pytest.fixture
def suspension_payment_email_template(email_template_factory):
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    next: {{ next_payment|date:"d.m.Y" }}
    acccount: {{ account_number }}
    variable: {{ variable_symbol }}
    specific: {{ specific_symbol }}
    note: "{{ note }}"
    deadline: {{ deadline|date:"d.m.Y" }}
    """
    return email_template_factory(
        type=EmailTemplate.Type.MEMBERSHIP_SUSPENSION, body=body
    )


@pytest.fixture
def suspension_payment_end_email_template(email_template_factory):
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    next: {{ next_payment|date:"d.m.Y" }}
    """
    return email_template_factory(
        type=EmailTemplate.Type.MEMBERSHIP_SUSPENSION_END, body=body
    )


@pytest.fixture
def payment_notification_email_template(email_template_factory):
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    next: {{ next_payment|date:"d.m.Y" }}
    acccount: {{ account_number }}
    variable: {{ variable_symbol }}
    specific: {{ specific_symbol }}
    note: "{{ note }}"
    """
    return email_template_factory(
        type=EmailTemplate.Type.PAYMENT_NOTIFICATION, body=body
    )


@pytest.fixture
def payment_reminder_email_template(email_template_factory):
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    next: {{ next_payment|date:"d.m.Y" }}
    acccount: {{ account_number }}
    variable: {{ variable_symbol }}
    specific: {{ specific_symbol }}
    note: "{{ note }}"
    deadline: {{ deadline|date:"d.m.Y" }}
    """
    return email_template_factory(type=EmailTemplate.Type.PAYMENT_REMINDER, body=body)


@pytest.fixture
def payment_repeated_email_template(email_template_factory):
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    next: {{ next_payment|date:"d.m.Y" }}
    date: {{ payment_date|date:"d.m.Y" }}
    acccount: {{ payment_account }}
    """
    return email_template_factory(type=EmailTemplate.Type.PAYMENT_REPEATED, body=body)


@pytest.fixture
def username_changed_email_template(email_template_factory):
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    old username: {{ old_username }}
    new username: {{ username }}
    """
    return email_template_factory(type=EmailTemplate.Type.USERNAME_CHANGED, body=body)


def assert_email(person, template, mailoutbox, snapshot):
    notification = Notification.objects.get(
        type=Notification.Type.EMAIL,
        recipient=person.registration_email,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        subject=template.subject,
        person=person,
    )
    assert notification.sent_at is not None
    assert len(mailoutbox) == 1
    msg = mailoutbox[0]
    assert msg.subject == notification.subject
    assert msg.body == notification.body
    assert msg.from_email == settings.DEFAULT_FROM_EMAIL
    assert list(msg.to) == [notification.recipient]
    assert list(msg.cc) == []
    assert list(msg.bcc) == [settings.DEFAULT_FROM_EMAIL]
    snapshot.assert_match(msg.body)


@pytest.mark.freeze_time("2020-02-03")
def test_resend_notifications(notification_factory):
    past = datetime(2020, 1, 1, tzinfo=timezone.utc)
    n1 = notification_factory(sent_at=past)
    n2 = notification_factory(sent_at=None)
    resend_notifications()
    n1.refresh_from_db()
    n2.refresh_from_db()
    assert n1.sent_at == past
    assert n2.sent_at == datetime(2020, 2, 3, tzinfo=timezone.utc)


def test_send_supporter_begin_email(
    person, supporter_begin_email_template, mailoutbox, snapshot
):
    send_supporter_begin_email(person)
    assert_email(person, supporter_begin_email_template, mailoutbox, snapshot)


def test_send_membership_begin_email(
    person, membership_begin_email_template, mailoutbox, snapshot
):
    send_membership_begin_email(person)
    assert_email(person, membership_begin_email_template, mailoutbox, snapshot)


def test_send_suspension_payment_email(
    person_factory,
    person_event_factory,
    date_gen,
    teams_set,
    suspension_payment_email_template,
    mailoutbox,
    snapshot,
):
    teams_set["ks_b"].people_db_id = 88
    teams_set["ks_b"].save()
    person = person_factory(
        home_team=teams_set["ks_b"],
        forum_id=13,
        display_first_name="Miyamoto",
        display_last_name="Musashi",
    )
    create_member(person, person_event_factory, date_gen)
    person.next_payment = date(2020, 7, 1)
    person.save()

    send_suspension_payment_email(person)

    assert_email(person, suspension_payment_email_template, mailoutbox, snapshot)


def test_send_suspension_payment_end_email(
    person_factory,
    person_event_factory,
    date_gen,
    teams_set,
    suspension_payment_end_email_template,
    mailoutbox,
    snapshot,
):
    person = person_factory(home_team=teams_set["ks_a"])
    create_suspended_member_by_payment(person, person_event_factory, date_gen)
    person.next_payment = date(2021, 9, 2)
    person.save()

    send_suspension_payment_end_email(person)

    assert_email(person, suspension_payment_end_email_template, mailoutbox, snapshot)


def test_send_payment_notification_email(
    person_factory,
    person_event_factory,
    date_gen,
    teams_set,
    payment_notification_email_template,
    mailoutbox,
    snapshot,
):
    teams_set["ks_a"].people_db_id = 42
    teams_set["ks_a"].save()
    person = person_factory(
        home_team=teams_set["ks_a"],
        forum_id=666,
        display_first_name="Freddy",
        display_last_name="Kruger",
    )
    create_member(person, person_event_factory, date_gen)
    person.next_payment = date(2020, 8, 10)
    person.save()

    send_payment_notification_email(person)

    assert_email(person, payment_notification_email_template, mailoutbox, snapshot)


def test_send_payment_reminder_email(
    person_factory,
    person_event_factory,
    date_gen,
    teams_set,
    payment_reminder_email_template,
    mailoutbox,
    snapshot,
):
    teams_set["ks_a"].people_db_id = 13
    teams_set["ks_a"].save()
    person = person_factory(
        home_team=teams_set["ks_a"],
        forum_id=1234,
        display_first_name="Molotov",
        display_last_name="Girl",
    )
    create_member(person, person_event_factory, date_gen)
    person.next_payment = date(2020, 8, 1)
    person.save()

    send_payment_reminder_email(person)

    assert_email(person, payment_reminder_email_template, mailoutbox, snapshot)


def test_send_payment_repeated_email(
    person_factory,
    person_event_factory,
    date_gen,
    teams_set,
    payment_repeated_email_template,
    payment_factory,
    mailoutbox,
    snapshot,
):
    person = person_factory(home_team=teams_set["ks_a"])
    create_member(person, person_event_factory, date_gen)
    person.next_payment = date(2020, 8, 1)
    person.save()
    payment = payment_factory(
        person=person, date=date(2020, 2, 4), account_number_full="123456789/2010"
    )

    send_payment_repeated_email(person, payment)

    assert_email(person, payment_repeated_email_template, mailoutbox, snapshot)


def test_send_person_event_notifications__missing_template(
    person_factory, teams_set, person_event_factory, mailoutbox, caplog
):
    person = person_factory(home_team=teams_set["ks_a"])
    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    send_person_event_notifications(event)
    assert not Notification.objects.exists()
    assert len(mailoutbox) == 0
    if not caplog.records:
        pytest.fail("Missing expected logging message.")


def test_send_person_event_notifications__membership_begin(
    person_factory,
    teams_set,
    person_event_factory,
    membership_begin_email_template,
    mailoutbox,
    snapshot,
):
    person = person_factory(home_team=teams_set["ks_a"])
    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    send_person_event_notifications(event)
    assert_email(person, membership_begin_email_template, mailoutbox, snapshot)


def test_send_person_event_notifications__supporter_begin(
    person_factory,
    teams_set,
    person_event_factory,
    supporter_begin_email_template,
    mailoutbox,
    snapshot,
):
    person = person_factory(home_team=teams_set["ks_a"])
    event = person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    send_person_event_notifications(event)
    assert_email(person, supporter_begin_email_template, mailoutbox, snapshot)


def test_send_person_event_notifications__suspension_payment(
    person_factory,
    teams_set,
    date_gen,
    person_event_factory,
    suspension_payment_email_template,
    mailoutbox,
    snapshot,
):
    teams_set["ks_b"].people_db_id = 112
    teams_set["ks_b"].save()
    person = person_factory(
        home_team=teams_set["ks_b"],
        forum_id=33,
        display_first_name="Stanislaw",
        display_last_name="Lem",
    )
    create_member(person, person_event_factory, date_gen)
    person.next_payment = date(2021, 5, 9)
    person.save()
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_PAYMENT
    )

    send_person_event_notifications(event)

    assert_email(person, suspension_payment_email_template, mailoutbox, snapshot)


def test_send_person_event_notifications__suspension_payment_end(
    person_factory,
    teams_set,
    date_gen,
    person_event_factory,
    suspension_payment_end_email_template,
    mailoutbox,
    snapshot,
):
    person = person_factory(home_team=teams_set["ks_a"])
    create_suspended_member_by_payment(person, person_event_factory, date_gen)
    person.next_payment = date(2021, 4, 20)
    person.save()
    event = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUSPENSION_PAYMENT_END,
    )

    send_person_event_notifications(event)

    assert_email(person, suspension_payment_end_email_template, mailoutbox, snapshot)


def test_send_person_event_notifications__payment_notification(
    person_factory,
    person_event_factory,
    date_gen,
    teams_set,
    payment_notification_email_template,
    mailoutbox,
    snapshot,
):
    teams_set["ks_a"].people_db_id = 123
    teams_set["ks_a"].save()
    person = person_factory(
        home_team=teams_set["ks_a"],
        forum_id=99,
        display_first_name="Ray",
        display_last_name="Bradbury",
    )
    create_member(person, person_event_factory, date_gen)
    person.next_payment = date(2021, 12, 7)
    person.save()
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_NOTIFICATION
    )

    send_person_event_notifications(event)

    assert_email(person, payment_notification_email_template, mailoutbox, snapshot)


def test_send_person_event_notifications__payment_reminder(
    person_factory,
    person_event_factory,
    date_gen,
    teams_set,
    payment_reminder_email_template,
    mailoutbox,
    snapshot,
):
    teams_set["ks_a"].people_db_id = 13
    teams_set["ks_a"].save()
    person = person_factory(
        home_team=teams_set["ks_a"],
        forum_id=1234,
        display_first_name="Molotov",
        display_last_name="Girl",
    )
    create_member(person, person_event_factory, date_gen)
    person.next_payment = date(2020, 8, 1)
    person.save()
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.PAYMENT_REMINDER
    )

    send_person_event_notifications(event)

    assert_email(person, payment_reminder_email_template, mailoutbox, snapshot)


def test_send_username_changed_email(
    person_factory, username_changed_email_template, mailoutbox, snapshot
):
    old_username = "pirate_boy"
    person = person_factory(username="Tomas.Jedno")
    send_username_changed_email(person, old_username)
    assert_email(person, username_changed_email_template, mailoutbox, snapshot)
