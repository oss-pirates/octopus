from datetime import datetime

import pytest
import pytz
from django.conf import settings

from people.models import PersonEvent

from ..models import EmailTemplate, Notification
from ..process import (
    resend_notifications,
    send_membership_begin_email,
    send_person_event_notifications,
    send_supporter_begin_email,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def person_events_side_effects_mock(mocker):
    mocker.patch("people.models.process_team_membership")
    mocker.patch("people.models.send_person_event_notifications")


@pytest.fixture
def membership_begin_email_template(email_template_factory):
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    """
    return email_template_factory(type=EmailTemplate.MEMBERSHIP_BEGIN, body=body)


@pytest.fixture
def supporter_begin_email_template(email_template_factory):
    body = """
    {% if gender == "M" %}Milý Piráte{% elif gender == "F" %}Milá Pirátko{% else %}Milý/á Piráte/tko{% endif %}
    """
    return email_template_factory(type=EmailTemplate.SUPPORTER_BEGIN, body=body)


def assert_email(person, template, mailoutbox, snapshot):
    notification = Notification.objects.get(
        type=Notification.EMAIL,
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
    past = datetime(2020, 1, 1, tzinfo=pytz.UTC)
    n1 = notification_factory(sent_at=past)
    n2 = notification_factory(sent_at=None)
    resend_notifications()
    n1.refresh_from_db()
    n2.refresh_from_db()
    assert n1.sent_at == past
    assert n2.sent_at == datetime(2020, 2, 3, tzinfo=pytz.UTC)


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


def test_send_person_event_notifications__membership_begin(
    person_factory,
    teams_set,
    person_event_factory,
    membership_begin_email_template,
    mailoutbox,
    snapshot,
):
    person = person_factory(home_team=teams_set["ks_a"])
    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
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
    event = person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    send_person_event_notifications(event)
    assert_email(person, supporter_begin_email_template, mailoutbox, snapshot)
