from datetime import date, datetime

import pytest
import pytz
from django.conf import settings

from notifications.models import EmailTemplate, Notification
from people.models import Person, PersonEvent
from people.tests.utils import create_member, create_suspended_member_by_payment

from ..process import (
    people_to_be_notified,
    people_to_be_reminded,
    people_to_be_suspended,
    people_with_overdue_payment,
    process_payment_notification,
    process_payment_reminder,
    process_suspension,
    process_suspension_end,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def person_events_side_effects_mock(mocker):
    mocker.patch("people.models.process_team_membership")
    mocker.patch("people.models.send_person_event_notifications")


@pytest.mark.freeze_time("2020-06-10")
def test_people_to_be_notified__filtered_by_timeframe(person_factory):
    person_factory(status=Person.MEMBER, next_payment=date(2020, 6, 9))
    p1 = person_factory(status=Person.MEMBER, next_payment=date(2020, 6, 10))
    p2 = person_factory(status=Person.MEMBER, next_payment=date(2020, 6, 24))
    person_factory(status=Person.MEMBER, next_payment=date(2020, 6, 25))
    assert set(people_to_be_notified()) == {p1, p2}


@pytest.mark.freeze_time("2020-06-10")
def test_people_to_be_notified__filtered_members(person_factory):
    person_factory(status=Person.SUPPORTER, next_payment=date(2020, 6, 15))
    person_factory(status=Person.DEAD, next_payment=date(2020, 6, 15))
    p1 = person_factory(status=Person.MEMBER, next_payment=date(2020, 6, 15))
    p2 = person_factory(status=Person.SUSPENDED_MEMBER, next_payment=date(2020, 6, 15))
    assert set(people_to_be_notified()) == {p1, p2}


@pytest.mark.freeze_time("2020-06-10")
def test_people_to_be_notified__already_notified(
    person_factory, person_event_factory, date_gen
):
    p1 = person_factory(next_payment=date(2020, 6, 15))
    create_member(p1, person_event_factory, date_gen)
    person_event_factory(
        person=p1, date=date(2020, 6, 5), event=PersonEvent.PAYMENT_NOTIFICATION
    )
    p2 = person_factory(status=Person.MEMBER, next_payment=date(2020, 6, 15))
    assert set(people_to_be_notified()) == {p2}


@pytest.mark.freeze_time("2020-07-17")
def test_people_to_be_reminded__filtered_by_timeframe(person_factory):
    p1 = person_factory(status=Person.MEMBER, next_payment=date(2020, 7, 1))
    p2 = person_factory(status=Person.MEMBER, next_payment=date(2020, 7, 10))
    person_factory(status=Person.MEMBER, next_payment=date(2020, 7, 11))
    assert set(people_to_be_reminded()) == {p1, p2}


@pytest.mark.freeze_time("2020-07-17")
def test_people_to_be_reminded__filtered_members(person_factory):
    person_factory(status=Person.SUPPORTER, next_payment=date(2020, 7, 1))
    person_factory(status=Person.DEAD, next_payment=date(2020, 7, 1))
    p1 = person_factory(status=Person.MEMBER, next_payment=date(2020, 7, 1))
    p2 = person_factory(status=Person.SUSPENDED_MEMBER, next_payment=date(2020, 7, 1))
    assert set(people_to_be_reminded()) == {p1, p2}


@pytest.mark.freeze_time("2020-07-17")
def test_people_to_be_reminded__already_notified(
    person_factory, person_event_factory, date_gen
):
    p1 = person_factory(next_payment=date(2020, 7, 1))
    create_member(p1, person_event_factory, date_gen)
    person_event_factory(
        person=p1, date=date(2020, 7, 8), event=PersonEvent.PAYMENT_REMINDER
    )
    p2 = person_factory(status=Person.MEMBER, next_payment=date(2020, 7, 1))
    assert set(people_to_be_reminded()) == {p2}


@pytest.mark.freeze_time("2020-8-1")
def test_process_payment_notification(
    teams_set,
    person_factory,
    person_event_factory,
    date_gen,
    email_template_factory,
    mailoutbox,
    snapshot,
):
    # prepare person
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
    # prepare email template
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    next: {{ next_payment|date:"d.m.Y" }}
    acccount: {{ account_number }}
    variable: {{ variable_symbol }}
    specific: {{ specific_symbol }}
    note: "{{ note }}"
    """
    template = email_template_factory(
        type=EmailTemplate.PAYMENT_NOTIFICATION, body=body
    )

    process_payment_notification(person)

    # check notification
    notification = Notification.objects.get(
        type=Notification.EMAIL,
        recipient=person.registration_email,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        subject=template.subject,
        person=person,
    )
    assert notification.sent_at == datetime(2020, 8, 1, tzinfo=pytz.UTC)
    # check person event
    assert PersonEvent.objects.filter(
        person=person,
        event=PersonEvent.PAYMENT_NOTIFICATION,
        date=date(2020, 8, 1),
        is_auto=True,
    ).exists()
    # check sent email
    assert len(mailoutbox) == 1
    msg = mailoutbox[0]
    assert msg.subject == notification.subject
    assert msg.body == notification.body
    assert msg.from_email == settings.DEFAULT_FROM_EMAIL
    assert list(msg.to) == [notification.recipient]
    assert list(msg.cc) == []
    assert list(msg.bcc) == [settings.DEFAULT_FROM_EMAIL]
    snapshot.assert_match(msg.body)


@pytest.mark.freeze_time("2020-8-7")
def test_process_payment_reminder(
    teams_set,
    person_factory,
    person_event_factory,
    date_gen,
    email_template_factory,
    mailoutbox,
    snapshot,
):
    # prepare person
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
    # prepare email template
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    next: {{ next_payment|date:"d.m.Y" }}
    acccount: {{ account_number }}
    variable: {{ variable_symbol }}
    specific: {{ specific_symbol }}
    note: "{{ note }}"
    deadline: {{ deadline|date:"d.m.Y" }}
    """
    template = email_template_factory(type=EmailTemplate.PAYMENT_REMINDER, body=body)

    process_payment_reminder(person)

    # check notification
    notification = Notification.objects.get(
        type=Notification.EMAIL,
        recipient=person.registration_email,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        subject=template.subject,
        person=person,
    )
    assert notification.sent_at == datetime(2020, 8, 7, tzinfo=pytz.UTC)
    # check person event
    assert PersonEvent.objects.filter(
        person=person,
        event=PersonEvent.PAYMENT_REMINDER,
        date=date(2020, 8, 7),
        is_auto=True,
    ).exists()
    # check sent email
    assert len(mailoutbox) == 1
    msg = mailoutbox[0]
    assert msg.subject == notification.subject
    assert msg.body == notification.body
    assert msg.from_email == settings.DEFAULT_FROM_EMAIL
    assert list(msg.to) == [notification.recipient]
    assert list(msg.cc) == []
    assert list(msg.bcc) == [settings.DEFAULT_FROM_EMAIL]
    snapshot.assert_match(msg.body)


@pytest.mark.freeze_time("2020-01-20")
def test_people_with_overdue_payment__filtered_by_timeframe(person_factory):
    p1 = person_factory(status=Person.MEMBER, next_payment=date(2020, 1, 1))
    p2 = person_factory(status=Person.MEMBER, next_payment=date(2020, 1, 4))
    person_factory(status=Person.MEMBER, next_payment=date(2020, 1, 10))
    assert list(people_with_overdue_payment()) == [p2, p1]


@pytest.mark.freeze_time("2020-01-20")
def test_people_with_overdue_payment__filtered_members(person_factory):
    person_factory(status=Person.SUPPORTER, next_payment=date(2020, 1, 1))
    person_factory(status=Person.DEAD, next_payment=date(2020, 1, 1))
    p1 = person_factory(status=Person.MEMBER, next_payment=date(2020, 1, 1))
    p2 = person_factory(status=Person.SUSPENDED_MEMBER, next_payment=date(2020, 1, 1))
    assert set(people_with_overdue_payment()) == {p1, p2}


@pytest.mark.freeze_time("2020-02-10")
def test_people_with_overdue_payment__annotated_with_dates(
    person, person_event_factory, date_gen
):
    create_member(person, person_event_factory, date_gen)
    person.next_payment = date(2020, 1, 20)
    person.save()
    person_event_factory(
        person=person, event=PersonEvent.PAYMENT_NOTIFICATION, date=date(2020, 1, 4)
    )
    person_event_factory(
        person=person, event=PersonEvent.PAYMENT_REMINDER, date=date(2020, 1, 27)
    )
    result = people_with_overdue_payment()
    assert set(result) == {person}
    assert result[0].payment_notification_date == date(2020, 1, 4)
    assert result[0].payment_reminder_date == date(2020, 1, 27)


@pytest.mark.freeze_time("2020-02-10")
def test_people_with_overdue_payment__annotated_with_dates__missing_notifications(
    person, person_event_factory, date_gen
):
    create_member(person, person_event_factory, date_gen)
    person.next_payment = date(2020, 1, 20)
    person.save()
    result = people_with_overdue_payment()
    assert set(result) == {person}
    assert result[0].payment_notification_date is None
    assert result[0].payment_reminder_date is None


@pytest.mark.freeze_time("2020-08-31")
def test_people_to_be_suspended__filtered_by_timeframe(person_factory):
    p1 = person_factory(status=Person.MEMBER, next_payment=date(2020, 7, 1))
    p2 = person_factory(status=Person.MEMBER, next_payment=date(2020, 7, 31))
    person_factory(status=Person.MEMBER, next_payment=date(2020, 8, 1))
    assert set(people_to_be_suspended()) == {p1, p2}


@pytest.mark.freeze_time("2020-08-31")
def test_people_to_be_suspended__filtered_members(person_factory):
    person_factory(status=Person.SUPPORTER, next_payment=date(2020, 7, 1))
    person_factory(status=Person.DEAD, next_payment=date(2020, 7, 1))
    p1 = person_factory(status=Person.MEMBER, next_payment=date(2020, 7, 1))
    person_factory(status=Person.SUSPENDED_MEMBER, next_payment=date(2020, 7, 1))
    assert set(people_to_be_suspended()) == {p1}


@pytest.mark.freeze_time("2020-08-20")
def test_process_suspension(
    teams_set,
    person_factory,
    person_event_factory,
    date_gen,
    email_template_factory,
    mailoutbox,
    snapshot,
):
    # prepare person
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
    # prepare email template
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    next: {{ next_payment|date:"d.m.Y" }}
    acccount: {{ account_number }}
    variable: {{ variable_symbol }}
    specific: {{ specific_symbol }}
    note: "{{ note }}"
    deadline: {{ deadline|date:"d.m.Y" }}
    """
    template = email_template_factory(
        type=EmailTemplate.MEMBERSHIP_SUSPENSION, body=body
    )

    process_suspension(person)

    # check notification
    notification = Notification.objects.get(
        type=Notification.EMAIL,
        recipient=person.registration_email,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        subject=template.subject,
        person=person,
    )
    assert notification.sent_at == datetime(2020, 8, 20, tzinfo=pytz.UTC)
    # check person event
    assert PersonEvent.objects.filter(
        person=person,
        event=PersonEvent.SUSPENSION_PAYMENT,
        date=date(2020, 8, 20),
        is_auto=True,
    ).exists()
    # check sent email
    assert len(mailoutbox) == 1
    msg = mailoutbox[0]
    assert msg.subject == notification.subject
    assert msg.body == notification.body
    assert msg.from_email == settings.DEFAULT_FROM_EMAIL
    assert list(msg.to) == [notification.recipient]
    assert list(msg.cc) == []
    assert list(msg.bcc) == [settings.DEFAULT_FROM_EMAIL]
    snapshot.assert_match(msg.body)
    # check suspension
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUSPENDED_MEMBER


@pytest.mark.freeze_time("2020-10-15")
def test_process_suspension_end(
    teams_set,
    person_factory,
    person_event_factory,
    date_gen,
    email_template_factory,
    mailoutbox,
    snapshot,
):
    # prepare person
    teams_set["ks_b"].people_db_id = 88
    teams_set["ks_b"].save()
    person = person_factory(
        home_team=teams_set["ks_b"],
        forum_id=13,
        display_first_name="Miyamoto",
        display_last_name="Musashi",
    )
    create_suspended_member_by_payment(person, person_event_factory, date_gen)
    person.next_payment = date(2020, 7, 1)
    person.save()
    # prepare email template
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    next: {{ next_payment|date:"d.m.Y" }}
    """
    template = email_template_factory(
        type=EmailTemplate.MEMBERSHIP_SUSPENSION_END, body=body
    )

    process_suspension_end(person)

    # check notification
    notification = Notification.objects.get(
        type=Notification.EMAIL,
        recipient=person.registration_email,
        hidden_recipient=settings.DEFAULT_FROM_EMAIL,
        subject=template.subject,
        person=person,
    )
    assert notification.sent_at == datetime(2020, 10, 15, tzinfo=pytz.UTC)
    # check sent email
    assert len(mailoutbox) == 1
    msg = mailoutbox[0]
    assert msg.subject == notification.subject
    assert msg.body == notification.body
    assert msg.from_email == settings.DEFAULT_FROM_EMAIL
    assert list(msg.to) == [notification.recipient]
    assert list(msg.cc) == []
    assert list(msg.bcc) == [settings.DEFAULT_FROM_EMAIL]
    snapshot.assert_match(msg.body)
