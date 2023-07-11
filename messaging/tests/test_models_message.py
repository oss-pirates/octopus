"""
Tests of model messsaging.Message
"""

import pytest
from django.contrib.auth.models import Group as AuthGroup
from faker import Faker

pytestmark = pytest.mark.django_db

fake = Faker()


def test_save_role(user, message_factory):
    group = AuthGroup.objects.first()
    user.set_active_group(group)
    message = message_factory(user=user)
    message.refresh_from_db()
    assert message.as_role == group.name


def test_get_recipients__people(person_factory, message):
    p1 = person_factory()
    p2 = person_factory()
    message.people.set([p1, p2])
    assert set(message.get_recipients()) == {p1, p2}


def test_get_recipients__teams(person_factory, team, team_membership_factory, message):
    p1 = person_factory()
    p2 = person_factory()
    p3 = person_factory()
    p4 = person_factory()
    team_membership_factory(team=team, person=p1)
    team_membership_factory(team=team, person=p2)
    team_membership_factory(team=team, person=p3, is_suspended=True)
    team_membership_factory(team=team, person=p4, ended_at=fake.past_date())
    message.teams.add(team)
    assert set(message.get_recipients()) == {p1, p2}


def test_get_recipients__groups(
    person_factory, group, group_membership_factory, message
):
    p1 = person_factory()
    p2 = person_factory()
    group_membership_factory(group=group, person=p1)
    group_membership_factory(group=group, person=p2)
    message.groups.add(group)
    assert set(message.get_recipients()) == {p1, p2}


def test_get_recipients__combined(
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
    assert set(message.get_recipients()) == {p1, p2, p3, p4, p5, p6}


def test_get_recipients__no_duplicates(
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
    assert message.get_recipients().count() == 2


def test_send__save_recipients(
    person_factory,
    team_factory,
    team_membership_factory,
    group_factory,
    group_membership_factory,
    message,
    mocker,
):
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
    assert set(message.get_recipients()) == {p1, p2, p3}
    assert set(message.recipients.all()) == {p1, p2, p3}


def test_get_recipients__after_send(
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

    assert set(message.get_recipients()) == {p1, p2, p3}
