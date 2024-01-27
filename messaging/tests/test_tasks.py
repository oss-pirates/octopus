from unittest import mock

import pytest
from celery.exceptions import Retry
from django.core.mail import EmailMessage
from faker import Faker

from people.models import Person

from ..models import (
    Message,
    MessagePersonRecipient,
    MessageTeamRecipient,
    VotingMessage,
    VotingMessageRecipient,
)
from ..tasks import (
    send_message,
    send_message_by_email,
    send_message_by_sms,
    send_message_by_team_zulip,
    send_message_by_zulip,
    send_scheduled_messages,
    send_voting_message,
    send_voting_message_by_email,
    send_voting_message_by_sms,
    send_voting_message_by_zulip,
    send_voting_message_sms,
)
from .utils import dummy_election_data

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture(autouse=True)
def helios_election_data_mock(mocker):
    mocker.patch(
        "sync.connections.helios_api.get_election", return_value=dummy_election_data
    )


@pytest.fixture
def message_with_person_and_team(
    message_factory, person_factory, team_factory, team_membership_factory
):
    person = person_factory(
        status=Person.Status.MEMBER,
        zulip_id=fake.pyint(),
        phone=f"+420{fake.pyint(100000000, 999999999)}",
        sms_info=True,
        sms_for_cf=True,
    )
    team = team_factory(zulip_id=fake.pyint())
    team_membership_factory(team=team, person=person)
    message = message_factory(by_email=True, by_zulip=True, by_team_zulip=True)
    message.teams.add(team)

    with mock.patch("messaging.tasks.send_message"):
        message.send()

    return message, person, team


@pytest.fixture
def voter1(person_factory):
    return person_factory(
        status=Person.Status.MEMBER,
        username="Voter1",
        zulip_id=fake.pyint(),
    )


@pytest.fixture
def voter2(person_factory):
    return person_factory(
        status=Person.Status.MEMBER,
        username="VOTER2",
        zulip_id=fake.pyint(),
    )


@pytest.fixture
def voter3(person_factory):
    return person_factory(
        status=Person.Status.MEMBER,
        username="voter3",
        phone=f"+420{fake.pyint(100000000, 999999999)}",
        sms_voting=True,
    )


@pytest.fixture
def voter4(person_factory):
    return person_factory(
        status=Person.Status.MEMBER,
        username="voter4",
        phone=f"+420{fake.pyint(100000000, 999999999)}",
        sms_voting=True,
    )


@pytest.fixture
def voter5(person_factory):
    return person_factory(
        username="voter5",
        zulip_id=fake.pyint(),
        phone=f"+420{fake.pyint(100000000, 999999999)}",
        sms_voting=True,
    )


@pytest.fixture
def voters(voter1, voter2, voter3, voter4, voter5):
    return (voter1, voter2, voter3, voter4, voter5)


@pytest.fixture
def voting_message_sent(voting_message_factory, voters):
    message = voting_message_factory(
        by_email=True, by_zulip=True, by_sms_voting=True, sms_body=fake.sentence()
    )
    with mock.patch("messaging.tasks.send_voting_message"):
        message.send()
    return message


@pytest.mark.parametrize("by_email", [True, False])
@pytest.mark.parametrize("by_zulip", [True, False])
@pytest.mark.parametrize("by_team_zulip", [True, False])
@pytest.mark.parametrize("by_sms_info, by_sms_for_cf", [(True, False), (False, True)])
def test_send_message(
    by_email,
    by_zulip,
    by_team_zulip,
    by_sms_info,
    by_sms_for_cf,
    message_with_person_and_team,
    mocker,
):
    m_send_email = mocker.patch("messaging.tasks.send_message_by_email")
    m_send_zulip = mocker.patch("messaging.tasks.send_message_by_zulip")
    m_send_team_zulip = mocker.patch("messaging.tasks.send_message_by_team_zulip")
    m_send_sms = mocker.patch("messaging.tasks.send_message_by_sms")

    message, person, team = message_with_person_and_team
    message.by_email = by_email
    message.by_zulip = by_zulip
    message.by_team_zulip = by_team_zulip
    message.by_sms_info = by_sms_info
    message.by_sms_for_cf = by_sms_for_cf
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

    if by_sms_info or by_sms_for_cf:
        m_send_sms.delay.assert_called_once_with(message.id, person.id)
    else:
        m_send_sms.delay.assert_not_called()


def test_send_message__when_disbaled(mocker, settings):
    settings.SEND_MESSAGES = False
    mocker.patch.object(Message.objects, "get", side_effect=RuntimeError)
    send_message(1)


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
        "messaging.tasks.zulip_api_messages.send_message_to_user", return_value=True
    )

    send_message_by_zulip(message.id, person.id)

    m_api.assert_called_once_with(person.zulip_id, message.body_with_subject_and_user)
    assert MessagePersonRecipient.objects.filter(
        message=message, person=person, sent_by_zulip=True
    ).exists()


def test_send_message_by_zulip__already_sent(message_with_person_and_team, mocker):
    message, person, team = message_with_person_and_team
    m_api = mocker.patch("messaging.tasks.zulip_api_messages")

    recipient = MessagePersonRecipient.objects.get(message=message, person=person)
    recipient.sent_by_zulip = True
    recipient.save()

    send_message_by_zulip(message.id, person.id)

    m_api.send_message_to_user.assert_not_called()


def test_send_message_by_zulip__retry_on_error(message_with_person_and_team, mocker):
    message, person, team = message_with_person_and_team
    mocker.patch(
        "messaging.tasks.zulip_api_messages.send_message_to_user", return_value=False
    )

    with pytest.raises(Retry):
        send_message_by_zulip(message.id, person.id)

    assert MessagePersonRecipient.objects.filter(
        message=message, person=person, sent_by_zulip=False
    ).exists()


def test_send_message_by_team_zulip(message_with_person_and_team, mocker):
    message, person, team = message_with_person_and_team
    m_api = mocker.patch(
        "messaging.tasks.zulip_api_messages.send_message_to_stream", return_value=True
    )

    send_message_by_team_zulip(message.id, team.id)

    m_api.assert_called_once_with(team.zulip_id, message.body_with_subject_and_user)

    assert MessageTeamRecipient.objects.filter(
        message=message, team=team, sent_by_zulip=True
    ).exists()


def test_send_message_by_team_zulip__already_sent(message_with_person_and_team, mocker):
    message, person, team = message_with_person_and_team
    m_api = mocker.patch(
        "messaging.tasks.zulip_api_messages.send_message_to_stream", return_value=True
    )

    recipient = MessageTeamRecipient.objects.get(message=message, team=team)
    recipient.sent_by_zulip = True
    recipient.save()

    send_message_by_team_zulip(message.id, team.id)

    m_api.assert_not_called()


def test_send_message_by_team_zulip__retry_on_error(
    message_with_person_and_team, mocker
):
    message, person, team = message_with_person_and_team
    mocker.patch(
        "messaging.tasks.zulip_api_messages.send_message_to_stream", return_value=False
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
        "messaging.tasks.zulip_api_messages.send_message_to_stream", return_value=True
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

    m_api.assert_not_called()


@pytest.mark.parametrize("by_sms_info, by_sms_for_cf", [(True, False), (False, True)])
def test_send_message_by_sms(
    message_with_person_and_team, mocker, settings, by_sms_info, by_sms_for_cf
):
    settings.SMS_GATE_URL = "https://sms.gate"
    settings.SMS_GATE_APPID = "testing"
    settings.SMS_GATE_TOKEN = "secret"
    message, person, team = message_with_person_and_team
    message.by_sms_info = by_sms_info
    message.by_sms_for_cf = by_sms_for_cf
    message.sms_body = fake.sentence()
    message.save()

    m_send = mocker.patch("messaging.tasks.pelikan_api.send_sms", return_value=True)

    send_message_by_sms(message.id, person.id)

    m_send.assert_called_once_with(person.phone, message.sms_body)

    assert MessagePersonRecipient.objects.filter(
        message=message,
        person=person,
        sent_by_sms_info=by_sms_info,
        sent_by_sms_for_cf=by_sms_for_cf,
    ).exists()


@pytest.mark.parametrize("by_sms_info, by_sms_for_cf", [(True, False), (False, True)])
def test_send_message_by_sms__already_sent(
    message_with_person_and_team, mocker, by_sms_info, by_sms_for_cf
):
    message, person, team = message_with_person_and_team
    message.by_sms_info = by_sms_info
    message.by_sms_for_cf = by_sms_for_cf
    message.sms_body = fake.sentence()
    message.save()
    m_send = mocker.patch("messaging.tasks.pelikan_api.send_sms")

    recipient = MessagePersonRecipient.objects.get(message=message, person=person)
    recipient.sent_by_sms_info = by_sms_info
    recipient.sent_by_sms_for_cf = by_sms_for_cf
    recipient.save()

    send_message_by_sms(message.id, person.id)

    m_send.assert_not_called()


@pytest.mark.parametrize("by_sms_info, by_sms_for_cf", [(True, False), (False, True)])
def test_send_message_by_sms__retry_on_error(
    message_with_person_and_team, mocker, settings, by_sms_info, by_sms_for_cf
):
    settings.SMS_GATE_URL = "https://sms.gate"
    settings.SMS_GATE_APPID = "testing"
    settings.SMS_GATE_TOKEN = "secret"
    message, person, team = message_with_person_and_team
    message.by_sms_info = by_sms_info
    message.by_sms_for_cf = by_sms_for_cf
    message.sms_body = fake.sentence()
    message.save()

    mocker.patch("messaging.tasks.pelikan_api.send_sms", return_value=False)

    with pytest.raises(Retry):
        send_message_by_sms(message.id, person.id)

    assert MessagePersonRecipient.objects.filter(
        message=message,
        person=person,
        sent_by_sms_info=False,
        sent_by_sms_for_cf=False,
    ).exists()


@pytest.mark.parametrize("by_email", [True, False])
@pytest.mark.parametrize("by_zulip", [True, False])
def test_send_voting_message(
    by_email, by_zulip, voting_message_factory, voters, mocker
):
    m_send_email = mocker.patch("messaging.tasks.send_voting_message_by_email")
    m_send_zulip = mocker.patch("messaging.tasks.send_voting_message_by_zulip")
    v1, v2, v3, v4, v5 = voters

    message = voting_message_factory(by_email=by_email, by_zulip=by_zulip)
    send_voting_message(message.id)

    if by_email:
        calls = [
            mock.call(message.id, v1.id),
            mock.call(message.id, v2.id),
            mock.call(message.id, v3.id),
            mock.call(message.id, v4.id),
            mock.call(message.id, v5.id),
        ]
        m_send_email.delay.assert_has_calls(calls, any_order=True)
    else:
        m_send_email.delay.assert_not_called()

    if by_zulip:
        calls = [
            mock.call(message.id, v1.id),
            mock.call(message.id, v2.id),
            mock.call(message.id, v5.id),
        ]
        m_send_zulip.delay.assert_has_calls(calls, any_order=True)
    else:
        m_send_zulip.delay.assert_not_called()


def test_send_voting_message__when_disbaled(mocker, settings):
    settings.SEND_MESSAGES = False
    mocker.patch.object(VotingMessage.objects, "get", side_effect=RuntimeError)
    send_voting_message(1)


@pytest.mark.parametrize("by_sms_voting", [True, False])
def test_send_voting_message_sms(by_sms_voting, voting_message_factory, voters, mocker):
    m_send_sms = mocker.patch("messaging.tasks.send_voting_message_by_sms")
    v1, v2, v3, v4, v5 = voters

    message = voting_message_factory(by_sms_voting=by_sms_voting)
    send_voting_message_sms(message.id)

    if by_sms_voting:
        calls = [
            mock.call(message.id, v3.id),
            mock.call(message.id, v4.id),
        ]
        m_send_sms.delay.assert_has_calls(calls, any_order=True)
    else:
        m_send_sms.delay.assert_not_called()


def test_send_voting_message_sms__when_disbaled(mocker, settings):
    settings.SEND_MESSAGES = False
    mocker.patch.object(VotingMessage.objects, "get", side_effect=RuntimeError)
    send_voting_message_sms(1)


def test_send_voting_message_by_email(voting_message_sent, mailoutbox, voter1):
    send_voting_message_by_email(voting_message_sent.id, voter1.id)
    msg = mailoutbox[0]
    assert msg.from_email == "Pirati - Helios Voting <helios@pirati.cz>"
    assert list(msg.to) == [voter1.first_available_email]
    assert msg.subject == voting_message_sent.subject
    assert msg.body == voting_message_sent.body_html()
    assert VotingMessageRecipient.objects.filter(
        voting_message=voting_message_sent, person=voter1, sent_by_email=True
    ).exists()


def test_send_voting_message_by_email__already_sent(
    voting_message_sent, mailoutbox, voter1
):
    recipient = VotingMessageRecipient.objects.get(
        voting_message=voting_message_sent, person=voter1
    )
    recipient.sent_by_email = True
    recipient.save()
    send_voting_message_by_email(voting_message_sent.id, voter1.id)
    assert len(mailoutbox) == 0


def test_send_voting_message_by_email__retry_on_error(
    voting_message_sent, voter1, mocker
):
    mocker.patch.object(EmailMessage, "send", side_effect=RuntimeError)
    with pytest.raises(Retry):
        send_voting_message_by_email(voting_message_sent.id, voter1.id)

    assert VotingMessageRecipient.objects.filter(
        voting_message=voting_message_sent, person=voter1, sent_by_email=False
    ).exists()


def test_send_voting_message_by_zulip(voting_message_sent, voter2, mocker):
    m_api = mocker.patch(
        "messaging.tasks.zulip_api_voting.send_message_to_user", return_value=True
    )
    send_voting_message_by_zulip(voting_message_sent.id, voter2.id)
    m_api.assert_called_once_with(
        voter2.zulip_id, voting_message_sent.body_with_subject_and_user
    )
    assert VotingMessageRecipient.objects.filter(
        voting_message=voting_message_sent, person=voter2, sent_by_zulip=True
    ).exists()


def test_send_voting_message_by_zulip__already_sent(
    voting_message_sent, voter2, mocker
):
    m_api = mocker.patch("messaging.tasks.zulip_api_voting")
    recipient = VotingMessageRecipient.objects.get(
        voting_message=voting_message_sent, person=voter2
    )
    recipient.sent_by_zulip = True
    recipient.save()
    send_voting_message_by_zulip(voting_message_sent.id, voter2.id)
    m_api.send_message_to_user.assert_not_called()


def test_send_voting_message_by_zulip__retry_on_error(
    voting_message_sent, voter2, mocker
):
    mocker.patch(
        "messaging.tasks.zulip_api_voting.send_message_to_user", return_value=False
    )
    with pytest.raises(Retry):
        send_voting_message_by_zulip(voting_message_sent.id, voter2.id)
    assert VotingMessageRecipient.objects.filter(
        voting_message=voting_message_sent, person=voter2, sent_by_zulip=False
    ).exists()


def test_send_voting_message_by_sms(voting_message_sent, voter3, mocker, settings):
    settings.SMS_GATE_URL = "https://sms.gate"
    settings.SMS_GATE_APPID = "testing"
    settings.SMS_GATE_TOKEN = "secret"

    m_send = mocker.patch("messaging.tasks.pelikan_api.send_sms", return_value=True)

    send_voting_message_by_sms(voting_message_sent.id, voter3.id)

    m_send.assert_called_once_with(voter3.phone, voting_message_sent.sms_body)

    assert VotingMessageRecipient.objects.filter(
        voting_message=voting_message_sent, person=voter3, sent_by_sms_voting=True
    ).exists()


def test_send_voting_message_by_sms__already_sent(voting_message_sent, voter3, mocker):
    m_send = mocker.patch("messaging.tasks.pelikan_api.send_sms")
    recipient = VotingMessageRecipient.objects.get(
        voting_message=voting_message_sent, person=voter3
    )
    recipient.sent_by_sms_voting = True
    recipient.save()
    send_voting_message_by_sms(voting_message_sent.id, voter3.id)
    m_send.assert_not_called()


def test_send_voting_message_by_sms__retry_on_error(
    voting_message_sent, voter3, mocker, settings
):
    settings.SMS_GATE_URL = "https://sms.gate"
    settings.SMS_GATE_APPID = "testing"
    settings.SMS_GATE_TOKEN = "secret"
    mocker.patch("messaging.tasks.pelikan_api.send_sms", return_value=False)
    with pytest.raises(Retry):
        send_voting_message_by_sms(voting_message_sent.id, voter3.id)
    assert VotingMessageRecipient.objects.filter(
        voting_message=voting_message_sent, person=voter3, sent_by_sms_voting=False
    ).exists()


def test_send_scheduled_messages__when_disabled(mocker, settings):
    settings.SEND_MESSAGES = False
    mocker.patch.object(Message.objects, "filter", side_effect=RuntimeError)
    send_scheduled_messages()


@pytest.mark.parametrize(
    "sent_at, is_scheduled, schedule_send_at",
    [
        (None, False, None),
        (None, False, fake.future_datetime()),
        (None, False, fake.past_datetime()),
        (fake.past_datetime(), False, None),
        (fake.past_datetime(), False, fake.past_datetime()),
        (fake.past_datetime(), True, fake.past_datetime()),
        (fake.past_datetime(), True, fake.future_datetime()),
        (None, True, fake.future_datetime()),
    ],
)
def test_send_scheduled_messages__message__ignore(
    message_factory, sent_at, is_scheduled, schedule_send_at, mocker
):
    message_factory(
        sent_at=sent_at, is_scheduled=is_scheduled, schedule_send_at=schedule_send_at
    )
    mocker.patch.object(Message, "send", side_effect=pytest.fail)
    send_scheduled_messages()


@pytest.mark.parametrize(
    "sent_at, is_scheduled, schedule_send_at",
    [
        (None, True, fake.past_datetime()),
    ],
)
def test_send_scheduled_messages__message(
    message_factory, sent_at, is_scheduled, schedule_send_at, mocker
):
    message_factory(
        sent_at=sent_at, is_scheduled=is_scheduled, schedule_send_at=schedule_send_at
    )
    m_send = mocker.patch.object(Message, "send")
    send_scheduled_messages()
    m_send.assert_called_once()


@pytest.mark.parametrize(
    "sent_at, is_scheduled, schedule_send_at",
    [
        (None, False, None),
        (None, False, fake.future_datetime()),
        (None, False, fake.past_datetime()),
        (fake.past_datetime(), False, None),
        (fake.past_datetime(), False, fake.past_datetime()),
        (fake.past_datetime(), True, fake.past_datetime()),
        (fake.past_datetime(), True, fake.future_datetime()),
        (None, True, fake.future_datetime()),
    ],
)
def test_send_scheduled_messages__voting_message__ignore(
    voting_message_factory, sent_at, is_scheduled, schedule_send_at, mocker
):
    voting_message_factory(
        sent_at=sent_at, is_scheduled=is_scheduled, schedule_send_at=schedule_send_at
    )
    mocker.patch.object(VotingMessage, "send", side_effect=pytest.fail)
    send_scheduled_messages()


@pytest.mark.parametrize(
    "sent_at, is_scheduled, schedule_send_at",
    [
        (None, True, fake.past_datetime()),
    ],
)
def test_send_scheduled_messages__voting_message(
    voting_message_factory, sent_at, is_scheduled, schedule_send_at, mocker
):
    voting_message_factory(
        sent_at=sent_at, is_scheduled=is_scheduled, schedule_send_at=schedule_send_at
    )
    m_send = mocker.patch.object(VotingMessage, "send")
    send_scheduled_messages()
    m_send.assert_called_once()


@pytest.mark.parametrize(
    "sms_sent_at, is_sms_scheduled, sms_schedule_send_at",
    [
        (None, False, None),
        (None, False, fake.future_datetime()),
        (None, False, fake.past_datetime()),
        (fake.past_datetime(), False, None),
        (fake.past_datetime(), False, fake.past_datetime()),
        (fake.past_datetime(), True, fake.past_datetime()),
        (fake.past_datetime(), True, fake.future_datetime()),
        (None, True, fake.future_datetime()),
    ],
)
def test_send_scheduled_messages__voting_message_sms__ignore(
    voting_message_factory, sms_sent_at, is_sms_scheduled, sms_schedule_send_at, mocker
):
    voting_message_factory(
        sms_sent_at=sms_sent_at,
        is_sms_scheduled=is_sms_scheduled,
        sms_schedule_send_at=sms_schedule_send_at,
    )
    mocker.patch.object(VotingMessage, "send_sms", side_effect=pytest.fail)
    send_scheduled_messages()


@pytest.mark.parametrize(
    "sms_sent_at, is_sms_scheduled, sms_schedule_send_at",
    [
        (None, True, fake.past_datetime()),
    ],
)
def test_send_scheduled_messages__voting_message_sms(
    voting_message_factory, sms_sent_at, is_sms_scheduled, sms_schedule_send_at, mocker
):
    voting_message_factory(
        sms_sent_at=sms_sent_at,
        is_sms_scheduled=is_sms_scheduled,
        sms_schedule_send_at=sms_schedule_send_at,
    )
    m_send = mocker.patch.object(VotingMessage, "send_sms")
    send_scheduled_messages()
    m_send.assert_called_once()
