import pytest
from django.db import IntegrityError

from ..models import Team, TeamMembership

pytestmark = pytest.mark.django_db


@pytest.fixture
def teams_set(team_factory):
    party = team_factory(type=Team.PARTY, name="Party")
    cf = team_factory(type=Team.CF, parent=party, name="CF")
    ks_a = team_factory(type=Team.KS, parent=party, name="KS A")
    ks_b = team_factory(type=Team.KS, parent=party, name="KS B")
    kf_a = team_factory(type=Team.KF, parent=ks_a, name="KF A")
    kf_b = team_factory(type=Team.KF, parent=ks_b, name="KF B")
    ms_a = team_factory(type=Team.MS, parent=ks_a, name="MS A")
    ms_b = team_factory(type=Team.MS, parent=ks_b, name="MS B")
    mf_a = team_factory(type=Team.MF, parent=ms_a, name="MF A")
    mf_b = team_factory(type=Team.MF, parent=ms_b, name="MF B")
    return {
        "party": party,
        "cf": cf,
        "ks_a": ks_a,
        "ks_b": ks_b,
        "kf_a": kf_a,
        "kf_b": kf_b,
        "ms_a": ms_a,
        "ms_b": ms_b,
        "mf_a": mf_a,
        "mf_b": mf_b,
    }


@pytest.mark.parametrize(
    "type, level",
    [
        # namátkový check několika variant
        (Team.CF, Team.ROOT),
        (Team.KF, Team.REGION),
        (Team.MF, Team.DISTRICT),
    ],
)
def test_team__save_level(team_factory, type, level):
    team = team_factory(type=type)
    assert team.level == level


@pytest.mark.parametrize(
    "type, expected",
    [
        # namátkový check několika variant
        (Team.PARTY, set()),
        (Team.CF, {TeamMembership.MEMBER}),
        (Team.KF, {TeamMembership.MEMBER, TeamMembership.GUEST_MEMBER}),
        (Team.KS, set()),
    ],
)
def test_team__available_roles(team_factory, type, expected):
    team = team_factory(type=type)
    assert isinstance(team.available_roles, dict)
    assert set(team.available_roles.keys()) == expected


@pytest.mark.parametrize(
    "type, parent_type",
    [
        # namátkový check několika variant
        (Team.CF, Team.PARTY),
        (Team.RP, Team.CF),
        (Team.KK, Team.CF),
        (Team.PKS, Team.KS),
        (Team.PMS, Team.MS),
    ],
)
def test_team__is_singleton(team_factory, type, parent_type):
    parent = team_factory(type=parent_type)
    team_factory(type=type, parent=parent)
    with pytest.raises(ValueError):
        team_factory(type=type, parent=parent)


@pytest.mark.parametrize(
    "type, parent_type",
    [
        # namátkový check několika variant
        (Team.CF, Team.PARTY),
        (Team.RP, Team.CF),
        (Team.KK, Team.CF),
        (Team.PKS, Team.KS),
        (Team.PMS, Team.MS),
    ],
)
def test_team__is_singleton__can_be_saved(team_factory, type, parent_type):
    parent = team_factory(type=parent_type)
    team = team_factory(type=type, parent=parent)
    try:
        team.save()
    except:
        pytest.fail("Should not raise!")


@pytest.mark.parametrize(
    "type, parent_type",
    [
        # namátkový check několika variant
        (Team.KS, Team.PARTY),
        (Team.MS, Team.KS),
        (Team.TEAM, Team.CF),
        (Team.KS_TEAM, Team.PKS),
    ],
)
def test_team__is_not_singleton(team_factory, type, parent_type):
    parent = team_factory(type=parent_type)
    team_factory(type=type, parent=parent)
    try:
        team_factory(type=type, parent=parent)
    except ValueError:
        pytest.fail("Unexpected ValueError for Team save.")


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
def test_team_membership__available_roles(
    team_factory, team_membership_factory, type, role
):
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
def test_team_membership__wrong_roles(
    team_factory, team_membership_factory, type, role
):
    team = team_factory(type=type)
    with pytest.raises(ValueError):
        team_membership_factory(team=team, role=role)


def test_team_membership__process_auto_membership__forums(
    teams_set, team_membership_factory, person
):
    team_membership_factory(
        person=person, team=teams_set["mf_a"], role=TeamMembership.MEMBER
    )
    assert TeamMembership.objects.filter(
        team=teams_set["kf_a"], person=person, role=TeamMembership.MEMBER
    ).exists()
    assert not TeamMembership.objects.filter(
        team=teams_set["kf_b"], person=person, role=TeamMembership.MEMBER
    ).exists()
    assert TeamMembership.objects.filter(
        team=teams_set["cf"], person=person, role=TeamMembership.MEMBER
    ).exists()


def test_team_membership__process_auto_membership__forums__already_member(
    teams_set, team_membership_factory, person
):
    team_membership_factory(
        person=person, team=teams_set["cf"], role=TeamMembership.MEMBER
    )
    try:
        team_membership_factory(
            person=person, team=teams_set["kf_a"], role=TeamMembership.MEMBER
        )
    except IntegrityError:
        pytest.fail("Unexpected IntegrityError.")
    try:
        team_membership_factory(
            person=person, team=teams_set["mf_a"], role=TeamMembership.MEMBER
        )
    except IntegrityError:
        pytest.fail("Unexpected IntegrityError.")


@pytest.mark.parametrize(
    "role", [TeamMembership.CF_REPRESENTATIVE, TeamMembership.KF_REPRESENTATIVE]
)
def test_team_membership__process_auto_membership__rv(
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
def test_team_membership__process_auto_membership__rv__already_member(
    team_factory, team_membership_factory, person, role
):
    rv = team_factory(type=Team.RV)
    team_membership_factory(person=person, team=rv, role=TeamMembership.MEMBER)
    try:
        team_membership_factory(person=person, team=rv, role=role)
    except IntegrityError:
        pytest.fail("Unexpected IntegrityError.")
