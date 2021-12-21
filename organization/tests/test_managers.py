from datetime import date

import pytest

pytestmark = pytest.mark.django_db

from ..models import GroupMembership, Team, TeamMembership


def test_team__live(team_factory):
    t1 = team_factory(is_terminated=False)
    t2 = team_factory(is_terminated=True)
    t3 = team_factory(is_terminated=False)
    assert set(Team.objects.live()) == {t1, t3}


def test_team_membership__suspended(team_membership_factory):
    tm1 = team_membership_factory()
    tm2 = team_membership_factory(is_suspended=True)
    tm3 = team_membership_factory()
    tm4 = team_membership_factory(is_suspended=True)
    assert set(TeamMembership.objects.suspended()) == {tm2, tm4}


def test_team_membership__not_suspended(team_membership_factory):
    tm1 = team_membership_factory()
    tm2 = team_membership_factory(is_suspended=True)
    tm3 = team_membership_factory()
    tm4 = team_membership_factory(is_suspended=True)
    assert set(TeamMembership.objects.not_suspended()) == {tm1, tm3}


@pytest.mark.freeze_time("2000-01-20")
@pytest.mark.parametrize(
    "started_at, ended_at, expected",
    [
        (None, None, True),
        (date(2000, 1, 19), None, True),
        (date(2000, 1, 20), None, True),
        (date(2000, 1, 21), None, False),
        (None, date(2000, 1, 21), True),
        (None, date(2000, 1, 20), True),
        (None, date(2000, 1, 19), False),
        (date(2000, 1, 19), date(2000, 1, 21), True),
        (date(2000, 1, 20), date(2000, 1, 20), True),
        (date(2000, 1, 15), date(2000, 1, 19), False),
        (date(2000, 1, 21), date(2000, 1, 25), False),
    ],
)
def test_team_membership__active__now(
    team_membership_factory, started_at, ended_at, expected
):
    tm = team_membership_factory(started_at=started_at, ended_at=ended_at)
    if expected:
        assert TeamMembership.objects.active().get() == tm
    else:
        assert TeamMembership.objects.active().exists() is False


@pytest.mark.parametrize(
    "started_at, ended_at, expected",
    [
        (None, None, True),
        (date(2020, 7, 19), None, True),
        (date(2020, 7, 20), None, True),
        (date(2020, 7, 21), None, False),
        (None, date(2020, 7, 21), True),
        (None, date(2020, 7, 20), True),
        (None, date(2020, 7, 19), False),
        (date(2020, 7, 19), date(2020, 7, 21), True),
        (date(2020, 7, 20), date(2020, 7, 20), True),
        (date(2020, 7, 15), date(2020, 7, 19), False),
        (date(2020, 7, 21), date(2020, 7, 25), False),
    ],
)
def test_team_membership__active__when(
    team_membership_factory, started_at, ended_at, expected
):
    when = date(2020, 7, 20)
    tm = team_membership_factory(started_at=started_at, ended_at=ended_at)
    if expected:
        assert TeamMembership.objects.active(when).get() == tm
    else:
        assert TeamMembership.objects.active(when).exists() is False


@pytest.mark.freeze_time("2000-01-20")
@pytest.mark.parametrize(
    "started_at, ended_at, expected",
    [
        (None, None, False),
        (date(2000, 1, 19), None, False),
        (date(2000, 1, 20), None, False),
        (date(2000, 1, 21), None, True),
        (None, date(2000, 1, 21), False),
        (None, date(2000, 1, 20), False),
        (None, date(2000, 1, 19), True),
        (date(2000, 1, 19), date(2000, 1, 21), False),
        (date(2000, 1, 20), date(2000, 1, 20), False),
        (date(2000, 1, 15), date(2000, 1, 19), True),
        (date(2000, 1, 21), date(2000, 1, 25), True),
    ],
)
def test_team_membership__not_active(
    team_membership_factory, started_at, ended_at, expected
):
    tm = team_membership_factory(started_at=started_at, ended_at=ended_at)
    if expected:
        assert TeamMembership.objects.not_active().get() == tm
    else:
        assert TeamMembership.objects.not_active().exists() is False


@pytest.mark.freeze_time("2000-01-20")
@pytest.mark.parametrize(
    "started_at, ended_at, expected",
    [
        (None, None, True),
        (date(2000, 1, 19), None, True),
        (date(2000, 1, 20), None, True),
        (date(2000, 1, 21), None, False),
        (None, date(2000, 1, 21), True),
        (None, date(2000, 1, 20), True),
        (None, date(2000, 1, 19), False),
        (date(2000, 1, 19), date(2000, 1, 21), True),
        (date(2000, 1, 20), date(2000, 1, 20), True),
        (date(2000, 1, 15), date(2000, 1, 19), False),
        (date(2000, 1, 21), date(2000, 1, 25), False),
    ],
)
def test_group_membership__active__now(
    group_membership_factory, started_at, ended_at, expected
):
    gm = group_membership_factory(started_at=started_at, ended_at=ended_at)
    if expected:
        assert GroupMembership.objects.active().get() == gm
    else:
        assert GroupMembership.objects.active().exists() is False


@pytest.mark.parametrize(
    "started_at, ended_at, expected",
    [
        (None, None, True),
        (date(2020, 7, 19), None, True),
        (date(2020, 7, 20), None, True),
        (date(2020, 7, 21), None, False),
        (None, date(2020, 7, 21), True),
        (None, date(2020, 7, 20), True),
        (None, date(2020, 7, 19), False),
        (date(2020, 7, 19), date(2020, 7, 21), True),
        (date(2020, 7, 20), date(2020, 7, 20), True),
        (date(2020, 7, 15), date(2020, 7, 19), False),
        (date(2020, 7, 21), date(2020, 7, 25), False),
    ],
)
def test_group_membership__active__when(
    group_membership_factory, started_at, ended_at, expected
):
    when = date(2020, 7, 20)
    gm = group_membership_factory(started_at=started_at, ended_at=ended_at)
    if expected:
        assert GroupMembership.objects.active(when).get() == gm
    else:
        assert GroupMembership.objects.active(when).exists() is False


@pytest.mark.freeze_time("2000-01-20")
@pytest.mark.parametrize(
    "started_at, ended_at, expected",
    [
        (None, None, False),
        (date(2000, 1, 19), None, False),
        (date(2000, 1, 20), None, False),
        (date(2000, 1, 21), None, True),
        (None, date(2000, 1, 21), False),
        (None, date(2000, 1, 20), False),
        (None, date(2000, 1, 19), True),
        (date(2000, 1, 19), date(2000, 1, 21), False),
        (date(2000, 1, 20), date(2000, 1, 20), False),
        (date(2000, 1, 15), date(2000, 1, 19), True),
        (date(2000, 1, 21), date(2000, 1, 25), True),
    ],
)
def test_group_membership__not_active(
    group_membership_factory, started_at, ended_at, expected
):
    gm = group_membership_factory(started_at=started_at, ended_at=ended_at)
    if expected:
        assert GroupMembership.objects.not_active().get() == gm
    else:
        assert GroupMembership.objects.not_active().exists() is False
