from datetime import date, timedelta

import pytest
from django.conf import settings
from faker import Faker

from notifications.models import EmailTemplate, Notification
from organization.models import Team
from payments.process import people_with_overdue_payment
from people.models import PersonEvent
from people.tests.utils import create_member

from ..management.commands.send_payments_summary_notifications import (
    create_summary_email_to_ao,
    create_summary_email_to_koks,
    create_summary_email_to_pos,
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
        person = person_factory(
            id=forum_id,
            next_payment=next_payment,
            home_team=teams_set[home_team],
            forum_id=forum_id,
            display_first_name=first_name,
            display_last_name=last_name,
            username=f"{first_name.lower()}.{last_name.lower()}",
        )
        create_member(person, person_event_factory, date_gen)
        person_event_factory(
            person=person,
            event=PersonEvent.PAYMENT_NOTIFICATION,
            date=next_payment - timedelta(days=14),
        )
        person_event_factory(
            person=person,
            event=PersonEvent.PAYMENT_REMINDER,
            date=next_payment + timedelta(days=7),
        )
        if suspended:
            person_event_factory(
                person=person,
                event=PersonEvent.SUSPENSION_PAYMENT,
                date=next_payment + timedelta(days=31),
            )

    return fun


@pytest.fixture
def dummy_people(prepare_person):
    prepare_person("John Wick", "ks_a", 101, date(2020, 5, 1), True)
    prepare_person("Wade Wilson", "ks_b", 202, date(2020, 5, 5), True)
    prepare_person("Han Solo", "ms_a", 303, date(2020, 6, 10))
    prepare_person("Tony Stark", "ms_b", 404, date(2020, 6, 15))


@pytest.mark.freeze_time("2020-07-01")
def test_create_summary_email_to_ao(email_template_factory, dummy_people, snapshot):
    subject = fake.sentence()
    email_template_factory(
        type=EmailTemplate.OVERDUE_PAYMENTS_TO_AO,
        format=EmailTemplate.HTML,
        subject=subject,
        body=dummy_body,
    )
    mark = fake.word()
    notification = create_summary_email_to_ao(mark)
    assert notification.type == Notification.EMAIL
    assert notification.subject == subject
    assert notification.is_html is True
    assert notification.recipient == settings.DEFAULT_FROM_EMAIL
    assert notification.hidden_recipient == settings.DEFAULT_FROM_EMAIL
    assert notification.mark == mark
    snapshot.assert_match(notification.body)


@pytest.mark.freeze_time("2020-07-01")
def test_create_summary_email_to_koks(
    email_template_factory,
    dummy_people,
    teams_set,
    team_factory,
    person_factory,
    team_membership_factory,
    snapshot,
):
    subject = fake.sentence()
    email_template_factory(
        type=EmailTemplate.OVERDUE_PAYMENTS_TO_KOKS,
        format=EmailTemplate.HTML,
        subject=subject,
        body=dummy_body,
    )
    team = teams_set["ks_a"]
    koks_email = fake.email()
    team_membership_factory(
        team=team_factory(type=Team.KOKS, parent=team),
        person=person_factory(registration_email=koks_email, contact_email=None),
    )
    mark = fake.word()
    people = [p for p in people_with_overdue_payment() if p.region == team]
    notification = create_summary_email_to_koks(mark, people, team)
    assert notification.type == Notification.EMAIL
    assert notification.subject == subject
    assert notification.is_html is True
    assert notification.recipient is None
    assert (
        notification.hidden_recipient == f"{koks_email},{settings.DEFAULT_FROM_EMAIL}"
    )
    assert notification.mark == mark
    snapshot.assert_match(notification.body)
