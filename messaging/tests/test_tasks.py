from unittest import mock

import pytest
from celery.exceptions import Retry
from django.core.mail import EmailMessage
from faker import Faker

pytestmark = pytest.mark.django_db

fake = Faker()

from ..models import MessagePersonRecipient, MessageTeamRecipient
from ..tasks import (
    send_message,
    send_message_by_email,
    send_message_by_team_zulip,
    send_message_by_zulip,
)


@pytest.fixture
def message_with_person_and_team(
    message_factory, person_factory, team_factory, team_membership_factory
):
    person = person_factory(zulip_id=fake.pyint())
    team = team_factory(zulip_id=fake.pyint())
    team_membership_factory(team=team, person=person)
    message = message_factory(by_email=True, by_zulip=True, by_team_zulip=True)
    message.teams.add(team)

    with mock.patch("messaging.tasks.send_message"):
        message.send()

    return message, person, team


@pytest.mark.parametrize(
    "by_email, by_zulip, by_team_zulip",
    [
        (True, True, True),
        (True, False, False),
        (False, True, False),
        (False, False, True),
    ],
)
def test_send_message(
    by_email, by_zulip, by_team_zulip, message_with_person_and_team, mocker
):
    m_send_email = mocker.patch("messaging.tasks.send_message_by_email")
    m_send_zulip = mocker.patch("messaging.tasks.send_message_by_zulip")
    m_send_team_zulip = mocker.patch("messaging.tasks.send_message_by_team_zulip")

    message, person, team = message_with_person_and_team
    message.by_email = by_email
    message.by_zulip = by_zulip
    message.by_team_zulip = by_team_zulip
    message.save()

    send_message(message.id)

    if by_email:
        m_send_email.delay.assert_called_once_with(message.id, person.id)
    else:
        m_send_email.delay.assert_not_called()

    if by_zulip:
        m_send_zulip.delay.assert_called_once_with(message.id, person.id)
    else:
        m_send_zulip.delay.assert_not_called()

    if by_team_zulip:
        m_send_team_zulip.delay.assert_called_once_with(message.id, team.id)
    else:
        m_send_team_zulip.delay.assert_not_called()


def test_send_message_by_email(message_with_person_and_team, mailoutbox):
    message, person, team = message_with_person_and_team

    send_message_by_email(message.id, person.id)

    msg = mailoutbox[0]
    assert msg.from_email == "Zprávy od Pirátů <zpravy@pirati.cz>"
    assert list(msg.to) == [person.first_available_email]
    assert msg.subject == message.subject
    assert msg.body == message.body_html()

    assert MessagePersonRecipient.objects.filter(
        message=message, person=person, sent_by_email=True
    ).exists()


def test_send_message_by_email__already_sent(message_with_person_and_team, mailoutbox):
    message, person, team = message_with_person_and_team

    recipient = MessagePersonRecipient.objects.get(message=message, person=person)
    recipient.sent_by_email = True
    recipient.save()

    send_message_by_email(message.id, person.id)

    assert len(mailoutbox) == 0


def test_send_message_by_email__retry_on_error(message_with_person_and_team, mocker):
    message, person, team = message_with_person_and_team

    mocker.patch.object(EmailMessage, "send", side_effect=RuntimeError)

    with pytest.raises(Retry):
        send_message_by_email(message.id, person.id)

    assert MessagePersonRecipient.objects.filter(
        message=message, person=person, sent_by_email=False
    ).exists()


def test_send_message_by_zulip(message_with_person_and_team, mocker):
    message, person, team = message_with_person_and_team
    m_api = mocker.patch(
        "messaging.tasks.zulip_api", **{"send_message_to_user.return_value": True}
    )

    send_message_by_zulip(message.id, person.id)

    m_api.send_message_to_user.assert_called_once_with(
        person.zulip_id, message.body_with_subject_and_user
    )

    assert MessagePersonRecipient.objects.filter(
        message=message, person=person, sent_by_zulip=True
    ).exists()


def test_send_message_by_zulip__already_sent(message_with_person_and_team, mocker):
    message, person, team = message_with_person_and_team
    m_api = mocker.patch("messaging.tasks.zulip_api")

    recipient = MessagePersonRecipient.objects.get(message=message, person=person)
    recipient.sent_by_zulip = True
    recipient.save()

    send_message_by_zulip(message.id, person.id)

    m_api.send_message_to_user.assert_not_called()


def test_send_message_by_zulip__retry_on_error(message_with_person_and_team, mocker):
    message, person, team = message_with_person_and_team
    mocker.patch(
        "messaging.tasks.zulip_api", **{"send_message_to_user.return_value": False}
    )

    with pytest.raises(Retry):
        send_message_by_zulip(message.id, person.id)

    assert MessagePersonRecipient.objects.filter(
        message=message, person=person, sent_by_zulip=False
    ).exists()


def test_send_message_by_team_zulip(message_with_person_and_team, mocker):
    message, person, team = message_with_person_and_team
    m_api = mocker.patch(
        "messaging.tasks.zulip_api", **{"send_message_to_stream.return_value": True}
    )

    send_message_by_team_zulip(message.id, team.id)

    m_api.send_message_to_stream.assert_called_once_with(
        team.zulip_id, message.body_with_subject_and_user
    )

    assert MessageTeamRecipient.objects.filter(
        message=message, team=team, sent_by_zulip=True
    ).exists()


def test_send_message_by_team_zulip__already_sent(message_with_person_and_team, mocker):
    message, person, team = message_with_person_and_team
    m_api = mocker.patch(
        "messaging.tasks.zulip_api", **{"send_message_to_stream.return_value": True}
    )

    recipient = MessageTeamRecipient.objects.get(message=message, team=team)
    recipient.sent_by_zulip = True
    recipient.save()

    send_message_by_team_zulip(message.id, team.id)

    m_api.send_message_to_stream.assert_not_called()


def test_send_message_by_team_zulip__retry_on_error(
    message_with_person_and_team, mocker
):
    message, person, team = message_with_person_and_team
    m_api = mocker.patch(
        "messaging.tasks.zulip_api", **{"send_message_to_stream.return_value": False}
    )

    with pytest.raises(Retry):
        send_message_by_team_zulip(message.id, team.id)

    assert MessageTeamRecipient.objects.filter(
        message=message, team=team, sent_by_zulip=False
    ).exists()


def test_send_message_by_team_zulip__already_sent_to_same_channel(
    team_factory, message_factory, mocker
):
    zulip_id = fake.pyint()
    t1 = team_factory(zulip_id=zulip_id)
    t2 = team_factory(zulip_id=zulip_id)
    m_api = mocker.patch(
        "messaging.tasks.zulip_api", **{"send_message_to_stream.return_value": True}
    )

    message = message_factory(by_team_zulip=True)
    message.teams.add(t1, t2)

    with mock.patch("messaging.tasks.send_message"):
        message.send()

    r1 = MessageTeamRecipient.objects.get(message=message, team=t1)
    r1.sent_by_zulip = True
    r1.save()

    send_message_by_team_zulip(message.id, t2.id)

    r2 = MessageTeamRecipient.objects.get(message=message, team=t2)
    assert r2.sent_by_zulip is True

    m_api.send_message_to_stream.assert_not_called()
