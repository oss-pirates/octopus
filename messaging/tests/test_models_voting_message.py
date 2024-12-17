"""
Tests of model messsaging.VotingMessage
"""

import pytest
from django.contrib.auth.models import Group as AuthGroup
from faker import Faker

from organization.models import TeamMembership
from people.models import Person
from users.config import GROUP_NAME_ADMIN_AO, GROUP_NAME_PKS

from ..models import VotingMessage
from .utils import dummy_election_data

pytestmark = pytest.mark.django_db

fake = Faker()


def past():
    return fake.past_datetime()


def future():
    return fake.future_datetime()


@pytest.fixture(autouse=True)
def helios_election_data_mock(mocker):
    mocker.patch(
        "sync.connections.helios_api.get_election", return_value=dummy_election_data
    )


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
        phone=fake.pyint(),
        sms_voting=True,
    )


@pytest.fixture
def voter4(person_factory):
    return person_factory(
        status=Person.Status.MEMBER,
        username="voter4",
        phone=fake.pyint(),
        sms_voting=True,
    )


@pytest.fixture
def voter5(person_factory):
    return person_factory(
        username="voter5",
        zulip_id=fake.pyint(),
        phone=fake.pyint(),
        sms_voting=True,
    )


@pytest.fixture
def voters(voter1, voter2, voter3, voter4, voter5):
    return (voter1, voter2, voter3, voter4, voter5)


def test_save_role(user, voting_message_factory):
    group = AuthGroup.objects.first()
    user.set_active_group(group)
    message = voting_message_factory(user=user)
    message.refresh_from_db()
    assert message.as_role == group.name


def test_get_person_recipients(voting_message, voters):
    assert set(voting_message.get_person_recipients()) == set(voters)


def test_get_voters_all(voting_message, voters):
    assert set(voting_message.get_voters_all()) == set(voters)


def test_get_voters_voted(voting_message, voter2, voter4):
    assert set(voting_message.get_voters_voted()) == {voter2, voter4}


def test_get_voters_not_voted(voting_message, voter1, voter3, voter5):
    assert set(voting_message.get_voters_not_voted()) == {voter1, voter3, voter5}


@pytest.mark.parametrize(
    "target_voters, expected",
    [
        (
            VotingMessage.TargetVoters.ALL,
            ("voter1", "voter2", "voter3", "voter4", "voter5"),
        ),
        (VotingMessage.TargetVoters.VOTED, ("voter2", "voter4")),
        (VotingMessage.TargetVoters.NOT_VOTED, ("voter1", "voter3", "voter5")),
    ],
)
def test_get_email_recipients(voting_message_factory, target_voters, expected, request):
    voting_message = voting_message_factory(target_voters=target_voters)
    expected = {request.getfixturevalue(v) for v in expected}
    assert set(voting_message.get_email_recipients()) == expected


@pytest.mark.parametrize(
    "target_voters, expected",
    [
        (VotingMessage.TargetVoters.ALL, ("voter1", "voter2", "voter5")),
        (VotingMessage.TargetVoters.VOTED, ("voter2",)),
        (VotingMessage.TargetVoters.NOT_VOTED, ("voter1", "voter5")),
    ],
)
def test_get_zulip_recipients(voting_message_factory, target_voters, expected, request):
    voting_message = voting_message_factory(target_voters=target_voters)
    expected = {request.getfixturevalue(v) for v in expected}
    assert set(voting_message.get_zulip_recipients()) == expected


@pytest.mark.parametrize(
    "target_voters_sms, expected",
    [
        (VotingMessage.TargetVoters.ALL, ("voter3", "voter4")),
        (VotingMessage.TargetVoters.VOTED, ("voter4",)),
        (VotingMessage.TargetVoters.NOT_VOTED, ("voter3",)),
    ],
)
def test_get_sms_voting_recipients(
    voting_message_factory, target_voters_sms, expected, request
):
    voting_message = voting_message_factory(target_voters_sms=target_voters_sms)
    expected = {request.getfixturevalue(v) for v in expected}
    assert set(voting_message.get_sms_voting_recipients()) == expected


@pytest.mark.parametrize("by_email", [True, False])
def test_has_any_recipient__email(voting_message_factory, by_email, voters):
    message = voting_message_factory(by_email=by_email)
    assert message.has_any_recipient() == by_email


@pytest.mark.parametrize("by_zulip", [True, False])
def test_has_any_recipient__zulip(voting_message_factory, by_zulip, voters):
    message = voting_message_factory(by_zulip=by_zulip)
    assert message.has_any_recipient() == by_zulip


@pytest.mark.parametrize("by_sms_voting", [True, False])
def test_has_any_recipient__sms_voting(voting_message_factory, by_sms_voting, voters):
    message = voting_message_factory(by_sms_voting=by_sms_voting)
    assert message.has_any_recipient() == by_sms_voting


def test_has_any_recipient__none(voting_message_factory):
    # no `voters` fixture used here, so there are no people
    message = voting_message_factory(by_email=True, by_zulip=True, by_sms_voting=True)
    assert message.has_any_recipient() is False


def test_send(
    voting_message_factory, voters, mocker, django_capture_on_commit_callbacks
):
    m_send = mocker.patch("messaging.tasks.send_voting_message")
    message = voting_message_factory(by_email=True)
    with django_capture_on_commit_callbacks(execute=True):
        message.send()
    message.refresh_from_db()
    assert message.sent_at is not None
    assert set(message.get_person_recipients()) == set(voters)
    assert set(message.person_recipients.all()) == set(voters)
    assert message.sms_sent_at is None
    m_send.delay.assert_called_once_with(message.id)


def test_get_person_recipients__after_send(
    voting_message_factory, voters, mocker, django_capture_on_commit_callbacks
):
    mocker.patch("messaging.tasks.send_voting_message")
    message = voting_message_factory(by_email=True)
    with django_capture_on_commit_callbacks(execute=True):
        message.send()
    message.refresh_from_db()
    assert set(message.person_recipients.all()) == set(voters)
    assert set(message.get_person_recipients()) == set(voters)


def test_send_sms(
    voting_message_factory, voters, mocker, django_capture_on_commit_callbacks
):
    m_send_sms = mocker.patch("messaging.tasks.send_voting_message_sms")
    message = voting_message_factory(by_sms_voting=True)
    with django_capture_on_commit_callbacks(execute=True):
        message.send_sms()
    message.refresh_from_db()
    assert message.sms_sent_at is not None
    assert message.sent_at is None
    m_send_sms.delay.assert_called_once_with(message.id)


def test_make_email_message(
    person_factory, voting_message_factory, email_account_factory, user_factory
):
    p1 = person_factory()
    email_account_factory(person=p1, email="employee@pirati.cz")
    user = user_factory(person=p1)
    person = person_factory(contact_email="please@help.me")
    subject = fake.sentence()
    body = fake.sentence()
    message = voting_message_factory(user=user, subject=subject, body=body)
    email = message.make_email_message(person)
    assert email.subject == subject
    assert email.body == f"<p>{body}</p>"
    assert email.from_email == "Pirati - Helios Voting <helios@pirati.cz>"
    assert email.to == ["please@help.me"]
    assert email.reply_to == ["employee@pirati.cz", "helios@pirati.cz"]
    assert email.content_subtype == "html"


def test_make_email_message__subject_postfix(voter1, voting_message_factory):
    subject = "Supernews"
    message = voting_message_factory(subject=subject)
    email = message.make_email_message(voter1, subject_postfix="(test)")
    assert email.subject == "Supernews (test)"


@pytest.mark.parametrize(
    "sms_body, expected",
    [
        (
            "Krátký zprávy zůstanou s diakritikou že ano.",
            "Krátký zprávy zůstanou s diakritikou že ano.",
        ),
        (
            "Delší zprávy nad 70 znaků o diakritiku přijdou. Je to limit v kódování SMS.",
            "Delsi zpravy nad 70 znaku o diakritiku prijdou. Je to limit v kodovani SMS.",
        ),
    ],
)
def test_save__clean_sms_body(sms_body, expected, voting_message_factory):
    message = voting_message_factory(sms_body=sms_body)
    message.refresh_from_db()
    assert message.sms_body == expected


def test_save__region(user, voting_message_factory, team_membership_factory, teams_set):
    team_membership_factory(
        person=user.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    group = AuthGroup.objects.get(name=GROUP_NAME_PKS)
    user.set_active_group(group)
    message = voting_message_factory(user=user)
    assert message.region == teams_set["ks_a"]


def test_save__region__clean(
    user, voting_message_factory, team_membership_factory, teams_set
):
    team_membership_factory(
        person=user.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    group = AuthGroup.objects.get(name=GROUP_NAME_ADMIN_AO)
    user.set_active_group(group)
    message = voting_message_factory(user=user, region=teams_set["ks_a"])
    assert message.region is None


def test_get_sms_costs__zero(voting_message_factory):
    # no `voters` fixture used so no sms recipients
    message = voting_message_factory(by_sms_voting=True)
    assert message.sms_costs == 0
    assert message.get_sms_costs() == 0


def test_get_sms_costs__not_sent(voting_message_factory, voters):
    message = voting_message_factory(by_sms_voting=True)
    assert message.sms_costs == 0
    assert message.get_sms_costs() == 160


def test_get_sms_costs__is_sent(voting_message_factory, voters, mocker):
    mocker.patch("messaging.tasks.send_voting_message")
    message = voting_message_factory(by_sms_voting=True)
    message.send()
    message.refresh_from_db()
    assert message.sms_costs == 0
    assert message.get_sms_costs() == 160


def test_get_sms_costs__sms_is_sent(voting_message_factory, voters, mocker):
    mocker.patch("messaging.tasks.send_voting_message_sms")
    message = voting_message_factory(by_sms_voting=True)
    message.send_sms()
    message.refresh_from_db()
    assert message.sms_costs == 160
    assert message.get_sms_costs() == 160


def test_send_sms__save_sms_costs(voting_message_factory, voters, mocker):
    mocker.patch("messaging.tasks.send_voting_message_sms")
    message = voting_message_factory(by_sms_voting=True)
    assert message.sms_costs == 0
    message.send_sms()
    message.refresh_from_db()
    assert message.sms_costs == 160


def test_send__save_recipients_counts(voting_message_factory, voters, mocker):
    mocker.patch("messaging.tasks.send_voting_message")
    message = voting_message_factory(by_email=True)
    assert message.email_recipients_count == 0
    assert message.zulip_recipients_count == 0
    assert message.sms_voting_recipients_count == 0
    message.send()
    message.refresh_from_db()
    assert message.email_recipients_count == 5
    assert message.zulip_recipients_count == 3
    assert message.sms_voting_recipients_count == 0


def test_send_sms__save_recipients_counts(voting_message_factory, voters, mocker):
    mocker.patch("messaging.tasks.send_voting_message_sms")
    message = voting_message_factory(by_email=True)
    assert message.email_recipients_count == 0
    assert message.zulip_recipients_count == 0
    assert message.sms_voting_recipients_count == 0
    message.send_sms()
    message.refresh_from_db()
    assert message.email_recipients_count == 0
    assert message.zulip_recipients_count == 0
    assert message.sms_voting_recipients_count == 2


def test_get_email_recipients_count__not_sent(voting_message_factory, voters):
    message = voting_message_factory(by_email=True)
    assert message.email_recipients_count == 0
    assert message.get_email_recipients_count() == 5


def test_get_email_recipients_count__is_sent(voting_message_factory, voters, mocker):
    mocker.patch("messaging.tasks.send_voting_message")
    message = voting_message_factory(by_email=True)
    message.send()
    message.refresh_from_db()
    assert message.email_recipients_count == 5
    assert message.get_email_recipients_count() == 5


def test_get_zulip_recipients_count__not_sent(voting_message_factory, voters):
    message = voting_message_factory(by_email=True)
    assert message.zulip_recipients_count == 0
    assert message.get_zulip_recipients_count() == 3


def test_get_zulip_recipients_count__is_sent(voting_message_factory, voters, mocker):
    mocker.patch("messaging.tasks.send_voting_message")
    message = voting_message_factory(by_email=True)
    message.send()
    message.refresh_from_db()
    assert message.zulip_recipients_count == 3
    assert message.get_zulip_recipients_count() == 3


def test_get_sms_voting_recipients_count__not_sent(voting_message_factory, voters):
    message = voting_message_factory(by_email=True)
    message.refresh_from_db()
    assert message.sms_voting_recipients_count == 0
    assert message.get_sms_voting_recipients_count() == 2


def test_get_sms_voting_recipients_count__is_sent(
    voting_message_factory, voters, mocker
):
    mocker.patch("messaging.tasks.send_voting_message")
    message = voting_message_factory(by_email=True)
    message.send()
    message.refresh_from_db()
    assert message.sms_voting_recipients_count == 0
    assert message.get_sms_voting_recipients_count() == 2


def test_get_sms_voting_recipients_count__sms_is_sent(
    voting_message_factory, voters, mocker
):
    mocker.patch("messaging.tasks.send_voting_message_sms")
    message = voting_message_factory(by_email=True)
    message.send_sms()
    message.refresh_from_db()
    assert message.sms_voting_recipients_count == 2
    assert message.get_sms_voting_recipients_count() == 2


@pytest.mark.parametrize(
    [
        "sent_at",
        "schedule_send_at",
        "is_scheduled",
        "sms_sent_at",
        "sms_schedule_send_at",
        "is_sms_scheduled",
        "expected_is_scheduled",
        "expected_is_sms_scheduled",
        "send_called",
        "send_sms_called",
        "same_schedule_dates",
    ],
    [
        # send now, send sms now
        (None, None, False, None, None, False, False, False, True, True, True),
        # schedule send and schedule sms send
        (None, future(), False, None, None, False, True, True, False, False, True),
        # send now, schedule sms send
        (None, None, False, None, future(), False, False, True, True, False, False),
        # schedule send and schedule different sms send
        (None, future(), False, None, future(), False, True, True, False, False, False),
        # already sent, sms already sent
        (past(), None, False, past(), None, False, False, False, False, False, True),
        # already sent and sms already scheduled
        (past(), None, False, None, future(), True, False, True, False, False, False),
        # already scheduled and sms already scheduled
        (None, future(), True, None, future(), True, True, True, False, False, False),
    ],
)
def test_schedule_send_or_send_now(
    voting_message_factory,
    mocker,
    sent_at,
    schedule_send_at,
    is_scheduled,
    sms_sent_at,
    sms_schedule_send_at,
    is_sms_scheduled,
    expected_is_scheduled,
    expected_is_sms_scheduled,
    send_called,
    send_sms_called,
    same_schedule_dates,
):
    message = voting_message_factory(
        sent_at=sent_at,
        schedule_send_at=schedule_send_at,
        is_scheduled=is_scheduled,
        sms_sent_at=sms_sent_at,
        sms_schedule_send_at=sms_schedule_send_at,
        is_sms_scheduled=is_sms_scheduled,
    )
    m_send = mocker.patch.object(message, "send")
    m_send_sms = mocker.patch.object(message, "send_sms")

    message.schedule_send_or_send_now()
    message.refresh_from_db()

    assert message.is_scheduled is expected_is_scheduled
    assert message.is_sms_scheduled is expected_is_sms_scheduled

    if same_schedule_dates:
        assert message.schedule_send_at == message.sms_schedule_send_at
    else:
        assert message.schedule_send_at != message.sms_schedule_send_at

    if send_called:
        m_send.assert_called_once()
    else:
        m_send.assert_not_called()

    if send_sms_called:
        m_send_sms.assert_called_once()
    else:
        m_send_sms.assert_not_called()
