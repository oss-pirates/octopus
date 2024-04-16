from datetime import date, timedelta

import pytest
from django.conf import settings
from faker import Faker

from notifications.models import EmailTemplate, Notification
from organization.models import Team, TeamMembership
from people.models import Person, PersonEvent
from people.tests.utils import create_member

from ..process import (
    create_summary_email_to_ao,
    create_summary_email_to_koks,
    create_summary_email_to_pos,
    people_to_be_notified,
    people_to_be_reminded,
    people_to_be_suspended,
    people_with_overdue_payment,
    process_payment_notification,
    process_payment_reminder,
    process_suspension,
)

pytestmark = pytest.mark.django_db

fake = Faker()


dummy_body = """Hi!
overdue:
{{ overdue_table|safe }}
suspended:
{{ suspended_table|safe }}
"""


@pytest.fixture
def prepare_person(person_factory, teams_set, person_event_factory, date_gen):
    def fun(name, home_team, forum_id, next_payment, suspended=False):
        first_name, last_name = name.split(" ")
        username = f"{first_name.lower()}.{last_name.lower()}"
        person = person_factory(
            id=forum_id,
            home_team=teams_set[home_team],
            forum_id=forum_id,
            display_first_name=first_name,
            display_last_name=last_name,
            username=username,
            contact_email=f"{username}@pirati.cz",
        )
        create_member(person, person_event_factory, date_gen)
        person.next_payment = next_payment
        person.save()
        person_event_factory(
            person=person,
            event=PersonEvent.Event.PAYMENT_NOTIFICATION,
            date=next_payment - timedelta(days=14),
        )
        person_event_factory(
            person=person,
            event=PersonEvent.Event.PAYMENT_REMINDER,
            date=next_payment + timedelta(days=7),
        )
        if suspended:
            person_event_factory(
                person=person,
                event=PersonEvent.Event.SUSPENSION_PAYMENT,
                date=next_payment + timedelta(days=31),
            )

    return fun


@pytest.fixture
def dummy_people(prepare_person):
    prepare_person("John Wick", "ks_a", 101, date(2020, 5, 1), True)
    prepare_person("Wade Wilson", "ks_b", 202, date(2020, 5, 5), True)
    prepare_person("Han Solo", "ms_a", 303, date(2020, 6, 10))
    prepare_person("Tony Stark", "ms_b", 404, date(2020, 6, 15))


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


@pytest.mark.freeze_time("2020-07-01")
def test_create_summary_email_to_ao(
    email_template_factory, dummy_people, team_factory, snapshot
):
    subject = fake.sentence()
    email_template_factory(
        type=EmailTemplate.Type.OVERDUE_PAYMENTS_TO_AO,
        subject=subject,
        body=dummy_body,
    )
    ao_team = team_factory(type=Team.Type.DEPARTMENT, shortcut_part="AO")
    mark = fake.word()
    notification = create_summary_email_to_ao(mark)
    assert notification.type == Notification.Type.EMAIL
    assert notification.subject == subject
    assert notification.recipient == settings.DEFAULT_FROM_EMAIL
    assert notification.copy_recipient is None
    assert notification.hidden_recipient is None
    assert notification.mark == mark
    assert notification.person is None
    assert notification.team == ao_team
    snapshot.assert_match(notification.body)


@pytest.mark.freeze_time("2020-07-01")
def test_create_summary_email_to_koks(
    email_template_factory,
    dummy_people,
    teams_extra,
    person_factory,
    team_membership_factory,
    snapshot,
):
    subject = fake.sentence()
    email_template_factory(
        type=EmailTemplate.Type.OVERDUE_PAYMENTS_TO_KOKS,
        subject=subject,
        body=dummy_body,
    )
    team = teams_extra["ks_a"]
    koks_email = fake.email()
    koks_team = teams_extra["koks_a"]
    team_membership_factory(
        team=koks_team,
        person=person_factory(registration_email=koks_email, contact_email=None),
    )
    mark = fake.word()
    people = [p for p in people_with_overdue_payment() if p.region == team]
    notification = create_summary_email_to_koks(mark, people, team)
    assert notification.type == Notification.Type.EMAIL
    assert notification.subject == subject
    assert notification.recipient is None
    assert notification.copy_recipient is None
    assert notification.hidden_recipient == koks_email
    assert notification.mark == mark
    assert notification.person is None
    assert notification.team == koks_team
    snapshot.assert_match(notification.body)


@pytest.mark.freeze_time("2020-07-01")
def test_create_summary_email_to_pos__region(
    email_template_factory,
    dummy_people,
    teams_set,
    person_factory,
    team_membership_factory,
    snapshot,
):
    subject = fake.sentence()
    email_template_factory(
        type=EmailTemplate.Type.OVERDUE_PAYMENTS_TO_POS,
        subject=subject,
        body=dummy_body,
    )
    team = teams_set["ks_b"]
    team_membership_factory(
        role=TeamMembership.Role.HEAD,
        team=teams_set["pks_b"],
        person=person_factory(
            status=Person.Status.MEMBER, contact_email="mew@pirati.cz", username="mew"
        ),
    )
    mark = fake.word()
    people = [p for p in people_with_overdue_payment() if p.region == team]
    notification = create_summary_email_to_pos(mark, people, team)
    assert notification.type == Notification.Type.EMAIL
    assert notification.subject == subject
    assert notification.recipient is None
    assert notification.copy_recipient is None
    assert notification.hidden_recipient == "mew@pirati.cz"
    assert notification.mark == mark
    assert notification.person is None
    assert notification.team == teams_set["pks_b"]
    snapshot.assert_match(notification.body)


@pytest.mark.freeze_time("2020-07-01")
def test_create_summary_email_to_pos__district(
    email_template_factory,
    dummy_people,
    teams_set,
    person_factory,
    team_membership_factory,
    snapshot,
):
    subject = fake.sentence()
    email_template_factory(
        type=EmailTemplate.Type.OVERDUE_PAYMENTS_TO_POS,
        subject=subject,
        body=dummy_body,
    )
    team = teams_set["ms_b"]
    team_membership_factory(
        role=TeamMembership.Role.HEAD,
        team=teams_set["pms_b"],
        person=person_factory(
            status=Person.Status.MEMBER,
            contact_email="onix@pirati.cz",
            username="onix",
        ),
    )
    mark = fake.word()
    people = [p for p in people_with_overdue_payment() if p.district == team]
    notification = create_summary_email_to_pos(mark, people, team)
    assert notification.type == Notification.Type.EMAIL
    assert notification.subject == subject
    assert notification.recipient is None
    assert notification.copy_recipient is None
    assert notification.hidden_recipient == "onix@pirati.cz"
    assert notification.mark == mark
    assert notification.person is None
    assert notification.team == teams_set["pms_b"]
    snapshot.assert_match(notification.body)
