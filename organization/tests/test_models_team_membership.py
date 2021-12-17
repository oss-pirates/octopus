"""
Tests of model organization.TeamMembership
"""

from datetime import date
from functools import partial

import pytest

from ..config import MembershipCondition
from ..models import Team, TeamMembership

pytestmark = pytest.mark.django_db

D = partial(date, 2000, 1)


@pytest.mark.parametrize(
    "type, role",
    [
        # namátkový check několika variant
        (Team.CF, TeamMembership.MEMBER),
        (Team.RP, TeamMembership.HEAD),
        (Team.RP, TeamMembership.DEPUTY_4),
        (Team.RV, TeamMembership.CF_REPRESENTATIVE),
        (Team.RV, TeamMembership.KF_REPRESENTATIVE),
        (Team.RV, TeamMembership.ASSISTANT),
        (Team.KF, TeamMembership.MEMBER),
        (Team.KF, TeamMembership.GUEST_MEMBER),
    ],
)
def test_available_roles(team_factory, team_membership_factory, type, role):
    team = team_factory(type=type)
    try:
        team_membership_factory(team=team, role=role)
    except ValueError:
        pytest.fail("Unexpected ValueError for TeamMembership save.")


@pytest.mark.parametrize(
    "type, role",
    [
        # namátkový check několika variant
        (Team.PARTY, TeamMembership.MEMBER),
        (Team.CF, TeamMembership.GUEST_MEMBER),
        (Team.RP, TeamMembership.MEMBER),
        (Team.RV, TeamMembership.HEAD),
        (Team.KF, TeamMembership.CF_REPRESENTATIVE),
        (Team.KF, TeamMembership.ASSISTANT),
        (Team.KS, TeamMembership.MEMBER),
        (Team.MS, TeamMembership.MEMBER),
    ],
)
def test_wrong_roles(team_factory, team_membership_factory, type, role):
    team = team_factory(type=type)
    with pytest.raises(ValueError):
        team_membership_factory(team=team, role=role)


@pytest.mark.parametrize(
    "started_at, ended_at",
    [
        (None, None),
        (D(1), None),
        (None, D(3)),
        (D(1), D(6)),
        (D(9), D(9)),
    ],
)
def test_correct_start_end(team_membership_factory, started_at, ended_at):
    try:
        team_membership_factory(started_at=started_at, ended_at=ended_at)
    except:
        pytest.fail()


def test_wrong_start_end(team_membership_factory):
    with pytest.raises(ValueError):
        team_membership_factory(
            started_at=date(2000, 1, 1), ended_at=date(1999, 12, 31)
        )


def test_order_by_role_order(team_membership_factory, team_factory):
    team = team_factory(type=Team.PKS)
    tm1 = team_membership_factory(team=team, role=TeamMembership.DEPUTY_2)
    tm2 = team_membership_factory(team=team, role=TeamMembership.DEPUTY_1)
    tm3 = team_membership_factory(team=team, role=TeamMembership.ASSISTANT)
    tm4 = team_membership_factory(team=team, role=TeamMembership.HEAD)
    tm5 = team_membership_factory(team=team, role=TeamMembership.DEPUTY_3)
    tm6 = team_membership_factory(team=team, role=TeamMembership.DEPUTY_4)
    expected = [tm4, tm2, tm1, tm5, tm6, tm3]
    assert list(TeamMembership.objects.all().order_by("role_order")) == expected


@pytest.mark.freeze_time("2000-01-20")
@pytest.mark.parametrize(
    "started_at, ended_at, expected",
    [
        (None, None, True),
        (D(19), None, True),
        (D(20), None, True),
        (D(21), None, False),
        (None, D(21), True),
        (None, D(20), True),
        (None, D(19), False),
        (D(19), D(21), True),
        (D(20), D(20), True),
        (D(15), D(19), False),
        (D(21), D(25), False),
    ],
)
def test_is_active(team_membership_factory, started_at, ended_at, expected):
    tm = team_membership_factory(started_at=started_at, ended_at=ended_at)
    assert tm.is_active() == expected


@pytest.mark.parametrize(
    "ex_started_at, ex_ended_at, started_at, ended_at, expected",
    [
        (None, None, None, None, True),
        (None, None, D(3), None, True),
        (None, None, None, D(4), True),
        (None, None, D(3), D(4), True),
        (D(1), None, None, None, True),
        (D(1), None, D(3), None, True),
        (D(1), None, None, D(4), True),
        (D(1), None, D(3), D(4), True),
        (None, D(9), None, None, True),
        (None, D(9), D(3), None, True),
        (None, D(9), None, D(4), True),
        (None, D(9), D(3), D(4), True),
        (D(1), D(9), D(3), D(4), True),
        (D(3), D(4), D(1), D(9), True),
        (D(3), D(4), None, None, True),
        (D(3), D(4), D(1), None, True),
        (D(3), D(4), None, D(9), True),
        (D(5), None, None, D(4), False),
        (D(5), None, D(3), D(4), False),
        (None, D(2), D(3), None, False),
        (None, D(2), D(3), D(4), False),
        (D(1), D(2), D(3), None, False),
        (D(1), D(2), D(3), D(4), False),
        (D(3), D(4), None, D(2), False),
        (D(3), D(4), D(1), D(2), False),
    ],
)
def test_has_collision(
    person,
    team,
    team_membership_factory,
    ex_started_at,
    ex_ended_at,
    started_at,
    ended_at,
    expected,
):
    tm = team_membership_factory(
        person=person,
        team=team,
        role=TeamMembership.MEMBER,
        started_at=ex_started_at,
        ended_at=ex_ended_at,
    )

    result = TeamMembership.has_collision(
        team, person, TeamMembership.MEMBER, started_at, ended_at
    )
    assert result == expected

    result_excluded = TeamMembership.has_collision(
        team, person, TeamMembership.MEMBER, started_at, ended_at, exclude_id=tm.id
    )
    assert result_excluded is False


@pytest.mark.parametrize(
    "ex_started_at, ex_ended_at, started_at, ended_at",
    [
        (None, None, None, None),
        (D(3), None, D(3), None),
        (None, D(6), None, D(6)),
        (D(3), D(6), D(3), None),
        (D(3), D(6), None, D(6)),
        (D(3), D(6), D(3), D(6)),
        (D(3), D(6), D(1), D(6)),
        (D(3), D(6), D(3), D(9)),
        (D(1), D(6), D(3), D(6)),
        (D(3), D(9), D(3), D(6)),
    ],
)
def test_has_collision__edge_cases(
    person,
    team,
    team_membership_factory,
    ex_started_at,
    ex_ended_at,
    started_at,
    ended_at,
):
    tm = team_membership_factory(
        person=person,
        team=team,
        role=TeamMembership.MEMBER,
        started_at=ex_started_at,
        ended_at=ex_ended_at,
    )

    result = TeamMembership.has_collision(
        team, person, TeamMembership.MEMBER, started_at, ended_at
    )
    assert result is True

    result_excluded = TeamMembership.has_collision(
        team, person, TeamMembership.MEMBER, started_at, ended_at, exclude_id=tm.id
    )
    assert result_excluded is False


def test_save__reset_user_auth_groups(user, mocker, team_membership_factory):
    m_reset = mocker.patch("users.utils.reset_user_auth_groups")
    team_membership_factory(person=user.person)
    m_reset.assert_called_once_with(user)


def test_save__reset_user_auth_groups__no_user(person, mocker, team_membership_factory):
    m_reset = mocker.patch("users.utils.reset_user_auth_groups")
    team_membership_factory(person=person)
    m_reset.assert_not_called()


@pytest.mark.parametrize(
    "team_name, role, is_suspended, expected",
    [
        (
            "kf_a",
            TeamMembership.MEMBER,
            False,
            MembershipCondition(
                type=Team.KF, role=TeamMembership.MEMBER, is_suspended=False
            ),
        ),
        (
            "mf_b",
            TeamMembership.GUEST_MEMBER,
            True,
            MembershipCondition(
                type=Team.MF, role=TeamMembership.GUEST_MEMBER, is_suspended=True
            ),
        ),
        (
            "pks_a",
            TeamMembership.DEPUTY_1,
            False,
            MembershipCondition(type=Team.PKS, role=TeamMembership.DEPUTY_1),
        ),
        (
            "pms_b",
            TeamMembership.HEAD,
            True,
            MembershipCondition(type=Team.PMS, role=TeamMembership.HEAD),
        ),
    ],
)
def test_membership_condition(
    teams_set, team_membership_factory, team_name, role, is_suspended, expected
):
    team = teams_set[team_name]
    tm = team_membership_factory(team=team, role=role, is_suspended=is_suspended)
    assert tm.membership_condition() == expected
