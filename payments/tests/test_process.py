from datetime import date

import pytest

from people.models import Person, PersonEvent
from people.tests.utils import create_member

from ..process import (
    people_to_be_notified,
    people_to_be_reminded,
    people_to_be_suspended,
    people_with_overdue_payment,
    process_payment_notification,
    process_payment_reminder,
    process_suspension,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def person_events_side_effects_mock(mocker):
    mocker.patch("people.models.person_event.process_email_account")
    mocker.patch("people.models.person_event.process_team_membership")
    mocker.patch("people.models.person_event.send_person_event_notifications")


@pytest.mark.freeze_time("2020-06-10")
def test_people_to_be_notified__filtered_by_timeframe(person_factory):
    person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 6, 9))
    p1 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 6, 10))
    p2 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 6, 24))
    person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 6, 25))
    assert set(people_to_be_notified()) == {p1, p2}


@pytest.mark.freeze_time("2020-06-10")
def test_people_to_be_notified__filtered_members(person_factory):
    person_factory(status=Person.Status.SUPPORTER, next_payment=date(2020, 6, 15))
    person_factory(status=Person.Status.DEAD, next_payment=date(2020, 6, 15))
    p1 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 6, 15))
    p2 = person_factory(
        status=Person.Status.SUSPENDED_MEMBER, next_payment=date(2020, 6, 15)
    )
    assert set(people_to_be_notified()) == {p1, p2}


@pytest.mark.freeze_time("2020-06-10")
def test_people_to_be_notified__already_notified(
    person_factory, person_event_factory, date_gen
):
    p1 = person_factory(next_payment=date(2020, 6, 15))
    create_member(p1, person_event_factory, date_gen)
    person_event_factory(
        person=p1, date=date(2020, 6, 5), event=PersonEvent.Event.PAYMENT_NOTIFICATION
    )
    p2 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 6, 15))
    assert set(people_to_be_notified()) == {p2}


@pytest.mark.freeze_time("2020-07-17")
def test_people_to_be_reminded__filtered_by_timeframe(person_factory):
    p1 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 7, 1))
    p2 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 7, 10))
    person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 7, 11))
    assert set(people_to_be_reminded()) == {p1, p2}


@pytest.mark.freeze_time("2020-07-17")
def test_people_to_be_reminded__filtered_members(person_factory):
    person_factory(status=Person.Status.SUPPORTER, next_payment=date(2020, 7, 1))
    person_factory(status=Person.Status.DEAD, next_payment=date(2020, 7, 1))
    p1 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 7, 1))
    p2 = person_factory(
        status=Person.Status.SUSPENDED_MEMBER, next_payment=date(2020, 7, 1)
    )
    assert set(people_to_be_reminded()) == {p1, p2}


@pytest.mark.freeze_time("2020-07-17")
def test_people_to_be_reminded__already_notified(
    person_factory, person_event_factory, date_gen
):
    p1 = person_factory(next_payment=date(2020, 7, 1))
    create_member(p1, person_event_factory, date_gen)
    person_event_factory(
        person=p1, date=date(2020, 7, 8), event=PersonEvent.Event.PAYMENT_REMINDER
    )
    p2 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 7, 1))
    assert set(people_to_be_reminded()) == {p2}


@pytest.mark.freeze_time("2020-8-1")
def test_process_payment_notification(
    teams_set, person_factory, person_event_factory, date_gen
):
    person = person_factory(home_team=teams_set["ks_a"])
    create_member(person, person_event_factory, date_gen)

    process_payment_notification(person)

    assert PersonEvent.objects.filter(
        person=person,
        event=PersonEvent.Event.PAYMENT_NOTIFICATION,
        date=date(2020, 8, 1),
        is_auto=True,
    ).exists()


@pytest.mark.freeze_time("2020-8-7")
def test_process_payment_reminder(
    teams_set, person_factory, person_event_factory, date_gen
):
    person = person_factory(home_team=teams_set["ks_a"])
    create_member(person, person_event_factory, date_gen)

    process_payment_reminder(person)

    assert PersonEvent.objects.filter(
        person=person,
        event=PersonEvent.Event.PAYMENT_REMINDER,
        date=date(2020, 8, 7),
        is_auto=True,
    ).exists()


@pytest.mark.freeze_time("2020-01-20")
def test_people_with_overdue_payment__filtered_by_timeframe(person_factory):
    p1 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 1, 1))
    p2 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 1, 4))
    person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 1, 10))
    assert list(people_with_overdue_payment()) == [p2, p1]


@pytest.mark.freeze_time("2020-01-20")
def test_people_with_overdue_payment__filtered_members(person_factory):
    person_factory(status=Person.Status.SUPPORTER, next_payment=date(2020, 1, 1))
    person_factory(status=Person.Status.DEAD, next_payment=date(2020, 1, 1))
    p1 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 1, 1))
    p2 = person_factory(
        status=Person.Status.SUSPENDED_MEMBER, next_payment=date(2020, 1, 1)
    )
    assert set(people_with_overdue_payment()) == {p1, p2}


@pytest.mark.freeze_time("2020-02-10")
def test_people_with_overdue_payment__annotated_with_dates(
    person, person_event_factory, date_gen
):
    create_member(person, person_event_factory, date_gen)
    person.next_payment = date(2020, 1, 20)
    person.save()
    person_event_factory(
        person=person,
        event=PersonEvent.Event.PAYMENT_NOTIFICATION,
        date=date(2020, 1, 4),
    )
    person_event_factory(
        person=person, event=PersonEvent.Event.PAYMENT_REMINDER, date=date(2020, 1, 27)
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
    p1 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 7, 1))
    p2 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 7, 31))
    person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 8, 1))
    assert set(people_to_be_suspended()) == {p1, p2}


@pytest.mark.freeze_time("2020-08-31")
def test_people_to_be_suspended__filtered_members(person_factory):
    person_factory(status=Person.Status.SUPPORTER, next_payment=date(2020, 7, 1))
    person_factory(status=Person.Status.DEAD, next_payment=date(2020, 7, 1))
    p1 = person_factory(status=Person.Status.MEMBER, next_payment=date(2020, 7, 1))
    person_factory(status=Person.Status.SUSPENDED_MEMBER, next_payment=date(2020, 7, 1))
    assert set(people_to_be_suspended()) == {p1}


@pytest.mark.freeze_time("2020-08-20")
def test_process_suspension(teams_set, person_factory, person_event_factory, date_gen):
    person = person_factory(home_team=teams_set["ks_a"])
    create_member(person, person_event_factory, date_gen)

    process_suspension(person)

    assert PersonEvent.objects.filter(
        person=person,
        event=PersonEvent.Event.SUSPENSION_PAYMENT,
        date=date(2020, 8, 20),
        is_auto=True,
    ).exists()
