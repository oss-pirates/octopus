import pytest

from ..models import Team, TeamMembership

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("type", [Team.KF, Team.KS_REGP])
def test_denormalize_person_region__has_effect(
    person, team_factory, team_membership_factory, type
):
    ks = team_factory(type=Team.KS)
    team = team_factory(type=type, parent=ks)
    team_membership_factory(person=person, team=team, role=TeamMembership.MEMBER)
    person.refresh_from_db(fields=["region"])
    assert person.region == ks


@pytest.mark.parametrize(
    "type",
    [
        Team.PKS,
        Team.KS_DEPARTMENT,
        Team.KS_COMMISSION,
        Team.KS_VS,
        Team.KS_VV,
        Team.KS_VK,
        Team.KS_TEAM,
    ],
)
def test_denormalize_person_region__no_effect(
    person, team_factory, team_membership_factory, type
):
    ks = team_factory(type=Team.KS)
    team = team_factory(type=type, parent=ks)
    team_membership_factory(person=person, team=team, role=TeamMembership.MEMBER)
    person.refresh_from_db(fields=["region"])
    assert person.region is None


def test_denormalize_person_region__no_guest_members(
    person, team_factory, team_membership_factory
):
    ks = team_factory(type=Team.KS)
    team = team_factory(type=Team.KF, parent=ks)
    team_membership_factory(person=person, team=team, role=TeamMembership.GUEST_MEMBER)
    person.refresh_from_db(fields=["region"])
    assert person.region is None


@pytest.mark.parametrize("type", [Team.KF, Team.KS_REGP])
def test_denormalize_person_region__clear(
    person, team_factory, team_membership_factory, type
):
    ks = team_factory(type=Team.KS)
    team = team_factory(type=type, parent=ks)
    tm = team_membership_factory(person=person, team=team, role=TeamMembership.MEMBER)
    person.refresh_from_db(fields=["region"])
    assert person.region == ks
    tm.delete()
    person.refresh_from_db(fields=["region"])
    assert person.region is None


@pytest.mark.parametrize("type", [Team.MF, Team.MS_REGP])
def test_denormalize_person_district__has_effect(
    person, team_factory, team_membership_factory, type
):
    ms = team_factory(type=Team.MS)
    team = team_factory(type=type, parent=ms)
    team_membership_factory(person=person, team=team, role=TeamMembership.MEMBER)
    person.refresh_from_db(fields=["district"])
    assert person.district == ms


@pytest.mark.parametrize(
    "type",
    [Team.PMS, Team.MS_VS, Team.MS_VV, Team.MS_VK, Team.MS_TEAM],
)
def test_denormalize_person_district__no_effect(
    person, team_factory, team_membership_factory, type
):
    ms = team_factory(type=Team.MS)
    team = team_factory(type=type, parent=ms)
    team_membership_factory(person=person, team=team, role=TeamMembership.MEMBER)
    person.refresh_from_db(fields=["district"])
    assert person.district is None


def test_denormalize_person_district__no_guest_members(
    person, team_factory, team_membership_factory
):
    ms = team_factory(type=Team.MS)
    team = team_factory(type=Team.MF, parent=ms)
    team_membership_factory(person=person, team=team, role=TeamMembership.GUEST_MEMBER)
    person.refresh_from_db(fields=["district"])
    assert person.district is None


@pytest.mark.parametrize("type", [Team.MF, Team.MS_REGP])
def test_denormalize_person_district__clear(
    person, team_factory, team_membership_factory, type
):
    ms = team_factory(type=Team.MS)
    team = team_factory(type=type, parent=ms)
    tm = team_membership_factory(person=person, team=team, role=TeamMembership.MEMBER)
    person.refresh_from_db(fields=["district"])
    assert person.district == ms
    tm.delete()
    person.refresh_from_db(fields=["district"])
    assert person.district is None
