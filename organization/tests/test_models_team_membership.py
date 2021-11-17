"""
Tests of model organization.TeamMembership
"""

from datetime import date

import pytest
from django.db import IntegrityError

from ..models import Team, TeamMembership

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "type, role",
    [
        # namátkový check několika variant
        (Team.CF, TeamMembership.MEMBER),
        (Team.RP, TeamMembership.HEAD),
        (Team.RP, TeamMembership.DEPUTY_4),
        (Team.RV, TeamMembership.MEMBER),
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
    "role", [TeamMembership.CF_REPRESENTATIVE, TeamMembership.KF_REPRESENTATIVE]
)
def test_process_auto_membership__rv(
    team_factory, team_membership_factory, person, role
):
    rv = team_factory(type=Team.RV)
    team_membership_factory(person=person, team=rv, role=role)
    assert TeamMembership.objects.filter(
        team=rv, person=person, role=TeamMembership.MEMBER
    ).exists()


@pytest.mark.parametrize(
    "role", [TeamMembership.CF_REPRESENTATIVE, TeamMembership.KF_REPRESENTATIVE]
)
def test_process_auto_membership__rv__already_member(
    team_factory, team_membership_factory, person, role
):
    rv = team_factory(type=Team.RV)
    team_membership_factory(person=person, team=rv, role=TeamMembership.MEMBER)
    try:
        team_membership_factory(person=person, team=rv, role=role)
    except IntegrityError:
        pytest.fail("Unexpected IntegrityError.")


@pytest.mark.parametrize(
    "started_at, ended_at",
    [
        (None, None),
        (date(2000, 1, 1), None),
        (None, date(2000, 7, 3)),
        (date(2000, 3, 4), date(2000, 5, 6)),
        (date(2000, 8, 9), date(2000, 8, 9)),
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
