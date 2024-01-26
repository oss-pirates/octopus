"""
Tests of model messsaging.Message
"""

import pytest
from django.contrib.auth.models import Group as AuthGroup
from faker import Faker

from organization.models import TeamMembership
from people.models import Person

pytestmark = pytest.mark.django_db

fake = Faker()


def test_save_role(user, message_factory):
    group = AuthGroup.objects.first()
    user.set_active_group(group)
    message = message_factory(user=user)
    message.refresh_from_db()
    assert message.as_role == group.name


def test_get_person_recipients__people(person_factory, message):
    p1 = person_factory()
    p2 = person_factory()
    message.people.set([p1, p2])
    assert set(message.get_person_recipients()) == {p1, p2}


def test_get_person_recipients__teams(
    person_factory, team, team_membership_factory, message
):
    p1 = person_factory()
    p2 = person_factory()
    p3 = person_factory()
    p4 = person_factory()
    team_membership_factory(team=team, person=p1)
    team_membership_factory(team=team, person=p2)
    team_membership_factory(team=team, person=p3, is_suspended=True)
    team_membership_factory(team=team, person=p4, ended_at=fake.past_date())
    message.teams.add(team)
    assert set(message.get_person_recipients()) == {p1, p2}


def test_get_person_recipients__groups(
    person_factory, group, group_membership_factory, message
):
    p1 = person_factory()
    p2 = person_factory()
    group_membership_factory(group=group, person=p1)
    group_membership_factory(group=group, person=p2)
    message.groups.add(group)
    assert set(message.get_person_recipients()) == {p1, p2}


def test_get_person_recipients__combined(
    person_factory,
    team_factory,
    team_membership_factory,
    group_factory,
    group_membership_factory,
    message,
):
    p1 = person_factory()
    p2 = person_factory()
    p3 = person_factory()
    p4 = person_factory()
    p5 = person_factory()
    p6 = person_factory()
    p7 = person_factory()
    p8 = person_factory()
    t1 = team_factory()
    t2 = team_factory()
    g1 = group_factory()
    g2 = group_factory()
    team_membership_factory(team=t1, person=p3)
    team_membership_factory(team=t2, person=p4)
    team_membership_factory(team=t1, person=p7, is_suspended=True)
    team_membership_factory(team=t2, person=p8, ended_at=fake.past_date())
    group_membership_factory(group=g1, person=p5)
    group_membership_factory(group=g2, person=p6)
    message.people.add(p1, p2)
    message.teams.add(t1, t2)
    message.groups.add(g1, g2)
    assert set(message.get_person_recipients()) == {p1, p2, p3, p4, p5, p6}


def test_get_person_recipients__no_duplicates(
    person_factory,
    team_factory,
    team_membership_factory,
    group_factory,
    group_membership_factory,
    message,
):
    p1 = person_factory()
    p2 = person_factory()
    t1 = team_factory()
    g1 = group_factory()
    team_membership_factory(team=t1, person=p1)
    team_membership_factory(team=t1, person=p2)
    group_membership_factory(group=g1, person=p1)
    group_membership_factory(group=g1, person=p2)
    message.people.add(p1, p2)
    message.teams.add(t1)
    message.groups.add(g1)
    assert message.get_person_recipients().count() == 2


def test_get_sms_info_recipients(person_factory, message):
    p1 = person_factory(phone=fake.pyint(), sms_info=True)
    p2 = person_factory(status=Person.Status.MEMBER, phone=fake.pyint(), sms_info=False)
    p3 = person_factory(status=Person.Status.MEMBER, phone=fake.pyint(), sms_info=True)
    p4 = person_factory(
        status=Person.Status.SUPPORTER, phone=fake.pyint(), sms_info=True
    )
    message.people.add(p1, p2, p3, p4)
    assert set(message.get_sms_info_recipients()) == {p3, p4}


def test_get_sms_for_cf_recipients(person_factory, message):
    p1 = person_factory(phone=fake.pyint(), sms_for_cf=True)
    p2 = person_factory(
        status=Person.Status.MEMBER, phone=fake.pyint(), sms_for_cf=True
    )
    p3 = person_factory(
        status=Person.Status.MEMBER, phone=fake.pyint(), sms_for_cf=False
    )
    p4 = person_factory(
        status=Person.Status.SUPPORTER, phone=fake.pyint(), sms_for_cf=True
    )
    message.people.add(p1, p2, p3, p4)
    assert set(message.get_sms_for_cf_recipients()) == {p2}


def test_get_email_recipients(
    person_factory,
    team_factory,
    team_membership_factory,
    group_factory,
    group_membership_factory,
    message,
):
    p1 = person_factory()
    p2 = person_factory()
    p3 = person_factory()
    p4 = person_factory()
    p5 = person_factory()
    t1 = team_factory()
    g1 = group_factory()
    team_membership_factory(team=t1, person=p3)
    team_membership_factory(team=t1, person=p4, is_suspended=True)
    group_membership_factory(group=g1, person=p5)
    message.people.add(p1, p2)
    message.teams.add(t1)
    message.groups.add(g1)
    assert set(message.get_email_recipients()) == {p1, p2, p3, p5}


def test_get_zulip_recipients(
    person_factory,
    team_factory,
    team_membership_factory,
    group_factory,
    group_membership_factory,
    message,
):
    p1 = person_factory(zulip_id=fake.pyint())
    p2 = person_factory()
    p3 = person_factory(zulip_id=fake.pyint())
    p4 = person_factory(zulip_id=fake.pyint())
    p5 = person_factory(zulip_id=fake.pyint())
    t1 = team_factory()
    g1 = group_factory()
    team_membership_factory(team=t1, person=p3)
    team_membership_factory(team=t1, person=p4, is_suspended=True)
    group_membership_factory(group=g1, person=p5)
    message.people.add(p1, p2)
    message.teams.add(t1)
    message.groups.add(g1)
    assert set(message.get_zulip_recipients()) == {p1, p3, p5}


def test_get_team_zulip_recipients(team_factory, message):
    t1 = team_factory(zulip_id=fake.pyint())
    t2 = team_factory()
    t3 = team_factory(zulip_id=fake.pyint())
    message.teams.add(t1, t2, t3)
    assert set(message.get_team_zulip_recipients()) == {t1, t3}


@pytest.mark.django_db(transaction=True)
def test_send(
    person_factory,
    team_factory,
    team_membership_factory,
    group_factory,
    group_membership_factory,
    message_factory,
    mocker,
):
    m_send = mocker.patch("messaging.tasks.send_message")

    message = message_factory(by_email=True)
    p1 = person_factory()
    p2 = person_factory()
    p3 = person_factory()
    t1 = team_factory()
    g1 = group_factory()
    team_membership_factory(team=t1, person=p2)
    group_membership_factory(group=g1, person=p3)
    message.people.add(p1)
    message.teams.add(t1)
    message.groups.add(g1)

    message.send()

    message.refresh_from_db()
    assert message.sent_at is not None
    assert set(message.get_person_recipients()) == {p1, p2, p3}
    assert set(message.person_recipients.all()) == {p1, p2, p3}
    assert set(message.team_recipients.all()) == {t1}
    m_send.delay.assert_called_once_with(message.id)


@pytest.mark.django_db(transaction=True)
def test_get_person_recipients__after_send(
    person_factory,
    team_factory,
    team_membership_factory,
    group_factory,
    group_membership_factory,
    message_factory,
    mocker,
):
    mocker.patch("messaging.tasks.send_message")

    message = message_factory(by_email=True)
    p1 = person_factory()
    p2 = person_factory()
    p3 = person_factory()
    p4 = person_factory()
    t1 = team_factory()
    g1 = group_factory()
    team_membership_factory(team=t1, person=p2)
    group_membership_factory(group=g1, person=p3)
    message.people.add(p1)
    message.teams.add(t1)
    message.groups.add(g1)

    message.send()

    message.refresh_from_db()
    message.people.add(p4)

    assert set(message.get_person_recipients()) == {p1, p2, p3}


@pytest.mark.parametrize("by_email", [True, False])
def test_has_any_recipient__email(person_factory, message_factory, by_email):
    person = person_factory()
    message = message_factory(by_email=by_email)
    message.people.add(person)
    assert message.has_any_recipient() == by_email


@pytest.mark.parametrize("by_zulip", [True, False])
def test_has_any_recipient__zulip(person_factory, message_factory, by_zulip):
    person = person_factory(zulip_id=fake.pyint())
    message = message_factory(by_zulip=by_zulip)
    message.people.add(person)
    assert message.has_any_recipient() == by_zulip


@pytest.mark.parametrize("by_team_zulip", [True, False])
def test_has_any_recipient__team_zulip(
    team_factory, team_membership_factory, message_factory, by_team_zulip
):
    team = team_factory(zulip_id=fake.pyint())
    team_membership_factory(team=team)
    message = message_factory(by_team_zulip=by_team_zulip)
    message.teams.add(team)
    assert message.has_any_recipient() == by_team_zulip


@pytest.mark.parametrize("by_sms_for_cf", [True, False])
def test_has_any_recipient__sms_for_cf(person_factory, message_factory, by_sms_for_cf):
    person = person_factory(
        status=Person.Status.MEMBER, phone=fake.pyint(), sms_for_cf=True
    )
    message = message_factory(by_sms_for_cf=by_sms_for_cf)
    message.people.add(person)
    assert message.has_any_recipient() == by_sms_for_cf


@pytest.mark.parametrize("by_sms_info", [True, False])
def test_has_any_recipient__sms_info(person_factory, message_factory, by_sms_info):
    person = person_factory(
        status=Person.Status.MEMBER, phone=fake.pyint(), sms_info=True
    )
    message = message_factory(by_sms_info=by_sms_info)
    message.people.add(person)
    assert message.has_any_recipient() == by_sms_info


def test_has_any_recipient__none(
    person_factory, team_factory, team_membership_factory, message_factory
):
    person = person_factory(
        zulip_id=None, phone=fake.pyint(), sms_info=True, sms_for_cf=True
    )
    team = team_factory(zulip_id=None)
    team_membership_factory(team=team, person=person)
    message = message_factory(
        by_email=False,
        by_zulip=True,
        by_team_zulip=True,
        by_sms_info=True,
        by_sms_for_cf=True,
    )
    message.teams.add(team)
    assert message.has_any_recipient() is False


@pytest.mark.django_db(transaction=True)
def test_send__no_recipients(
    person,
    message_factory,
    mocker,
):
    m_send = mocker.patch("messaging.tasks.send_message")

    message = message_factory(by_email=False, by_zulip=False, by_team_zulip=True)
    message.people.add(person)

    with pytest.raises(ValueError):
        message.send()

    message.refresh_from_db()
    assert message.is_sent is False
    m_send.assert_not_called()


def test_make_email_message(
    person_factory, message_factory, email_account_factory, user_factory
):
    p1 = person_factory()
    email_account_factory(person=p1, email="employee@pirati.cz")
    user = user_factory(person=p1)
    person = person_factory(contact_email="please@help.me")
    subject = fake.sentence()
    body = fake.sentence()
    message = message_factory(user=user, subject=subject, body=body)
    email = message.make_email_message(person)
    assert email.subject == subject
    assert email.body == f"<p>{body}</p>"
    assert email.from_email == "Zprávy od Pirátů <zpravy@pirati.cz>"
    assert email.to == ["please@help.me"]
    assert email.reply_to == ["employee@pirati.cz"]
    assert email.content_subtype == "html"


def test_make_email_message__subject_postfix(person_factory, message_factory):
    person = person_factory()
    subject = "Supernews"
    message = message_factory(subject=subject)
    email = message.make_email_message(person, subject_postfix="(test)")
    assert email.subject == "Supernews (test)"


def test_make_email_message__user_as_email_sender(
    person_factory, message_factory, user_factory
):
    p1 = person_factory(display_first_name="Bilbo", display_last_name="Pytlík")
    user = user_factory(person=p1)
    person = person_factory()
    message = message_factory(user=user, user_as_email_sender=True)
    email = message.make_email_message(person)
    assert email.from_email == "Bilbo Pytlík <zpravy@pirati.cz>"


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
def test_save__clean_sms_body(sms_body, expected, message_factory):
    message = message_factory(sms_body=sms_body)
    message.refresh_from_db()
    assert message.sms_body == expected


def test_save__region(user, message_factory, team_membership_factory, teams_set):
    team_membership_factory(
        person=user.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    group = AuthGroup.objects.get(name="Člen PKS")
    user.set_active_group(group)
    message = message_factory(user=user)
    assert message.region == teams_set["ks_a"]


def test_save__region__clean(user, message_factory, team_membership_factory, teams_set):
    team_membership_factory(
        person=user.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    group = AuthGroup.objects.get(name="Správce AO")
    user.set_active_group(group)
    message = message_factory(user=user, region=teams_set["ks_a"])
    assert message.region is None


@pytest.mark.parametrize("sms_info, sms_for_cf", [(True, False), (False, True)])
def test_get_sms_costs__zero(message_factory, person_factory, sms_info, sms_for_cf):
    person = person_factory(
        status=Person.Status.MEMBER,
        phone=fake.pyint(),
        sms_info=False,
        sms_for_cf=False,
    )
    message = message_factory(by_sms_info=sms_info, by_sms_for_cf=sms_for_cf)
    message.people.add(person)
    message.refresh_from_db()
    assert message.sms_costs == 0
    assert message.get_sms_costs() == 0


@pytest.mark.parametrize("sms_info, sms_for_cf", [(True, False), (False, True)])
def test_get_sms_costs__not_sent(message_factory, person_factory, sms_info, sms_for_cf):
    p1 = person_factory(
        status=Person.Status.MEMBER,
        phone=fake.pyint(),
        sms_info=sms_info,
        sms_for_cf=sms_for_cf,
    )
    p2 = person_factory(
        status=Person.Status.MEMBER,
        phone=fake.pyint(),
        sms_info=sms_info,
        sms_for_cf=sms_for_cf,
    )
    message = message_factory(by_sms_info=sms_info, by_sms_for_cf=sms_for_cf)
    message.people.add(p1)
    message.refresh_from_db()
    assert message.sms_costs == 0
    assert message.get_sms_costs() == 80
    message.people.add(p2)
    message.refresh_from_db()
    assert message.sms_costs == 0
    assert message.get_sms_costs() == 160


@pytest.mark.parametrize("sms_info, sms_for_cf", [(True, False), (False, True)])
def test_get_sms_costs__is_sent(
    message_factory, person_factory, mocker, sms_info, sms_for_cf
):
    mocker.patch("messaging.tasks.send_message")
    p1 = person_factory(
        status=Person.Status.MEMBER,
        phone=fake.pyint(),
        sms_info=sms_info,
        sms_for_cf=sms_for_cf,
    )
    p2 = person_factory(
        status=Person.Status.MEMBER,
        phone=fake.pyint(),
        sms_info=sms_info,
        sms_for_cf=sms_for_cf,
    )
    message = message_factory(by_sms_info=sms_info, by_sms_for_cf=sms_for_cf)
    message.people.add(p1)
    message.send()
    message.refresh_from_db()
    assert message.sms_costs == 80
    assert message.get_sms_costs() == 80
    message.people.add(p2)
    message.refresh_from_db()
    assert message.sms_costs == 80
    assert message.get_sms_costs() == 80


@pytest.mark.parametrize("sms_info, sms_for_cf", [(True, False), (False, True)])
def test_send__save_sms_costs(
    message_factory, person_factory, mocker, sms_info, sms_for_cf
):
    mocker.patch("messaging.tasks.send_message")
    p1 = person_factory(
        status=Person.Status.MEMBER,
        phone=fake.pyint(),
        sms_info=sms_info,
        sms_for_cf=sms_for_cf,
    )
    message = message_factory(by_sms_info=sms_info, by_sms_for_cf=sms_for_cf)
    message.people.add(p1)
    assert message.sms_costs == 0
    message.send()
    message.refresh_from_db()
    assert message.sms_costs == 80


def test_send__save_recipients_counts(message_factory, person_factory, mocker):
    mocker.patch("messaging.tasks.send_message")
    p1 = person_factory(
        status=Person.Status.MEMBER,
        phone=fake.pyint(),
        sms_info=True,
        sms_for_cf=True,
    )
    p2 = person_factory(
        status=Person.Status.MEMBER,
        phone=fake.pyint(),
        sms_info=True,
        sms_for_cf=False,
        zulip_id=fake.pyint(),
    )
    p3 = person_factory()
    p4 = person_factory(zulip_id=fake.pyint())
    p5 = person_factory(zulip_id=fake.pyint())
    message = message_factory(by_email=True)
    message.people.add(p1, p2, p3, p4, p5)
    assert message.email_recipients_count == 0
    assert message.zulip_recipients_count == 0
    assert message.sms_info_recipients_count == 0
    assert message.sms_for_cf_recipients_count == 0
    message.send()
    message.refresh_from_db()
    assert message.email_recipients_count == 5
    assert message.zulip_recipients_count == 3
    assert message.sms_info_recipients_count == 2
    assert message.sms_for_cf_recipients_count == 1


def test_get_sms_info_recipients_count__not_sent(message_factory, person_factory):
    p1 = person_factory(
        status=Person.Status.MEMBER,
        phone=fake.pyint(),
        sms_info=True,
    )
    p2 = person_factory(
        status=Person.Status.MEMBER,
        phone=fake.pyint(),
        sms_info=True,
    )
    message = message_factory(by_email=True)
    message.people.add(p1)
    message.refresh_from_db()
    assert message.sms_info_recipients_count == 0
    assert message.get_sms_info_recipients_count() == 1
    message.people.add(p2)
    message.refresh_from_db()
    assert message.sms_info_recipients_count == 0
    assert message.get_sms_info_recipients_count() == 2


def test_get_sms_info_recipients_count__is_sent(
    message_factory, person_factory, mocker
):
    mocker.patch("messaging.tasks.send_message")
    p1 = person_factory(
        status=Person.Status.MEMBER,
        phone=fake.pyint(),
        sms_info=True,
        sms_for_cf=True,
    )
    p2 = person_factory(
        status=Person.Status.MEMBER,
        phone=fake.pyint(),
        sms_info=True,
        sms_for_cf=True,
    )
    message = message_factory(by_email=True)
    message.people.add(p1)
    message.send()
    message.refresh_from_db()
    assert message.sms_info_recipients_count == 1
    assert message.get_sms_info_recipients_count() == 1
    message.people.add(p2)
    message.refresh_from_db()
    assert message.sms_info_recipients_count == 1
    assert message.get_sms_info_recipients_count() == 1


def test_get_email_recipients_count__not_sent(message_factory, person_factory):
    p1 = person_factory()
    p2 = person_factory()
    message = message_factory(by_email=True)
    message.people.add(p1)
    message.refresh_from_db()
    assert message.email_recipients_count == 0
    assert message.get_email_recipients_count() == 1
    message.people.add(p2)
    message.refresh_from_db()
    assert message.email_recipients_count == 0
    assert message.get_email_recipients_count() == 2


def test_get_email_recipients_count__is_sent(message_factory, person_factory, mocker):
    mocker.patch("messaging.tasks.send_message")
    p1 = person_factory()
    p2 = person_factory()
    message = message_factory(by_email=True)
    message.people.add(p1)
    message.send()
    message.refresh_from_db()
    assert message.email_recipients_count == 1
    assert message.get_email_recipients_count() == 1
    message.people.add(p2)
    message.refresh_from_db()
    assert message.email_recipients_count == 1
    assert message.get_email_recipients_count() == 1


def test_get_zulip_recipients_count__not_sent(message_factory, person_factory):
    p1 = person_factory(zulip_id=fake.pyint())
    p2 = person_factory(zulip_id=fake.pyint())
    message = message_factory(by_email=True)
    message.people.add(p1)
    message.refresh_from_db()
    assert message.zulip_recipients_count == 0
    assert message.get_zulip_recipients_count() == 1
    message.people.add(p2)
    message.refresh_from_db()
    assert message.zulip_recipients_count == 0
    assert message.get_zulip_recipients_count() == 2


def test_get_zulip_recipients_count__is_sent(message_factory, person_factory, mocker):
    mocker.patch("messaging.tasks.send_message")
    p1 = person_factory(zulip_id=fake.pyint())
    p2 = person_factory(zulip_id=fake.pyint())
    message = message_factory(by_email=True)
    message.people.add(p1)
    message.send()
    message.refresh_from_db()
    assert message.zulip_recipients_count == 1
    assert message.get_zulip_recipients_count() == 1
    message.people.add(p2)
    message.refresh_from_db()
    assert message.zulip_recipients_count == 1
    assert message.get_zulip_recipients_count() == 1


@pytest.mark.django_db(transaction=True)
def test_schedule_send_or_send_now__send_now(message_factory, person_factory, mocker):
    m_send = mocker.patch("messaging.tasks.send_message")
    message = message_factory(by_email=True)
    p1 = person_factory()
    message.people.add(p1)
    message.schedule_send_or_send_now()
    message.refresh_from_db()
    assert message.is_sent is True
    assert message.is_scheduled is False
    m_send.delay.assert_called_once_with(message.id)


@pytest.mark.django_db(transaction=True)
def test_schedule_send_or_send_now__schedule(message_factory, person_factory, mocker):
    m_send = mocker.patch("messaging.tasks.send_message")
    message = message_factory(by_email=True, schedule_send_at=fake.future_datetime())
    p1 = person_factory()
    message.people.add(p1)
    message.schedule_send_or_send_now()
    message.refresh_from_db()
    assert message.is_sent is False
    assert message.is_scheduled is True
    m_send.delay.assert_not_called()


def test_schedule_send_or_send_now__already_sent(
    message_factory, person_factory, mocker
):
    message = message_factory(by_email=True, sent_at=fake.past_datetime())
    p1 = person_factory()
    message.people.add(p1)
    mocker.patch.object(message, "save", side_effect=pytest.fail)
    mocker.patch.object(message, "send", side_effect=pytest.fail)
    message.schedule_send_or_send_now()


def test_schedule_send_or_send_now__already_scheduled(
    message_factory, person_factory, mocker
):
    message = message_factory(
        by_email=True, schedule_send_at=fake.future_datetime(), is_scheduled=True
    )
    p1 = person_factory()
    message.people.add(p1)
    mocker.patch.object(message, "save", side_effect=pytest.fail)
    mocker.patch.object(message, "send", side_effect=pytest.fail)
    message.schedule_send_or_send_now()
