"""
Tests of model organization.Team
"""

import pytest
from faker import Faker

from people.models import Person

from ..models import Team, TeamMembership

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.mark.parametrize(
    "type, level",
    [
        # namátkový check několika variant
        (Team.CF, Team.Level.ROOT),
        (Team.KF, Team.Level.REGION),
        (Team.MF, Team.Level.DISTRICT),
    ],
)
def test_save_level(team_factory, type, level):
    team = team_factory(type=type)
    assert team.level == level


@pytest.mark.parametrize(
    "type, expected",
    [
        # namátkový check několika variant
        (Team.PARTY, set()),
        (Team.CF, {TeamMembership.Role.MEMBER}),
        (Team.KF, {TeamMembership.Role.MEMBER, TeamMembership.Role.GUEST_MEMBER}),
        (Team.KS, set()),
    ],
)
def test_available_roles(team_factory, type, expected):
    team = team_factory(type=type)
    assert isinstance(team.available_roles, dict)
    assert set(team.available_roles.keys()) == expected


@pytest.mark.parametrize(
    "type, expected",
    [
        # namátkový check několika variant
        (Team.PARTY, False),
        (Team.CF, False),
        (Team.KF, False),
        (Team.KS, False),
        (Team.PKS, True),
        (Team.DEPARTMENT, True),
        (Team.MS_TEAM, True),
    ],
)
def test_has_editable_members(team_factory, type, expected):
    team = team_factory(type=type)
    assert team.has_editable_members == expected


@pytest.mark.parametrize(
    "type, parent_type",
    [
        # namátkový check několika variant
        (Team.CEN, Team.PARTY),
        (Team.CF, Team.CEN),
        (Team.RP, Team.CEN),
        (Team.KK, Team.CEN),
        (Team.PKS, Team.KS),
        (Team.PMS, Team.MS),
    ],
)
def test_is_singleton(team_factory, type, parent_type):
    parent = team_factory(type=parent_type)
    team_factory(type=type, parent=parent)
    with pytest.raises(ValueError):
        team_factory(type=type, parent=parent)


@pytest.mark.parametrize(
    "type, parent_type",
    [
        # namátkový check několika variant
        (Team.CEN, Team.PARTY),
        (Team.CF, Team.CEN),
        (Team.RP, Team.CEN),
        (Team.KK, Team.CEN),
        (Team.PKS, Team.KS),
        (Team.PMS, Team.MS),
    ],
)
def test_is_singleton__can_be_saved(team_factory, type, parent_type):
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
def test_is_not_singleton(team_factory, type, parent_type):
    parent = team_factory(type=parent_type)
    team_factory(type=type, parent=parent)
    try:
        team_factory(type=type, parent=parent)
    except ValueError:
        pytest.fail("Unexpected ValueError for Team save.")


def test_full_name__region(team_factory):
    team = team_factory(type=Team.KS, name="KS Boat")
    assert team.full_name() == "KS Boat"


def test_full_name__district(team_factory):
    parent = team_factory(type=Team.KS, name="KS Boat")
    team = team_factory(type=Team.MS, name="MS Below Deck", parent=parent)
    assert team.full_name() == "KS Boat – MS Below Deck"


def test_full_name__wrong_type(team_factory):
    team = team_factory(type=Team.KF)
    with pytest.raises(NotImplementedError):
        team.full_name()


@pytest.mark.parametrize(
    "type, parent_type",
    [
        # namátkový check několika variant
        (Team.KF, Team.PARTY),
        (Team.PMS, Team.CF),
        (Team.KK, Team.KS),
        (Team.MS_TEAM, Team.KS),
    ],
)
def test_wrong_parent(team_factory, type, parent_type):
    parent = team_factory(type=parent_type)
    with pytest.raises(ValueError):
        team_factory(type=type, parent=parent)


def test_group_email__pks(team_factory):
    team = team_factory(type=Team.PKS, name="PKS Žluťoučký kraj")
    assert team.group_email == "zlutouckykraj@pirati.cz"


def test_group_email__pms(team_factory):
    team = team_factory(type=Team.PMS, name="PMS Ďábelské Ódy")
    assert team.group_email == "dabelskeody@pirati.cz"


def test_members_emails(team, person_factory, team_membership_factory):
    p1 = person_factory(
        status=Person.Status.MEMBER,
        registration_email="pikachu@pokemon.jp",
        contact_email=None,
        username="pikachu",
    )
    p2 = person_factory(
        status=Person.Status.MEMBER,
        registration_email="charmander@pokemon.jp",
        contact_email="info@charmander.name",
        username="charmander",
    )
    p3 = person_factory(
        status=Person.Status.SUPPORTER,
        registration_email="bulbasaur@pokemon.jp",
        contact_email=None,
        username="bulbasaur",
    )
    p4 = person_factory(
        status=Person.Status.MEMBER,
        registration_email="squirtle@pokemon.jp",
        contact_email=None,
        username="squirtle",
    )
    p5 = person_factory(
        status=Person.Status.MEMBER,
        registration_email="metapod@pokemon.jp",
        contact_email=None,
        username="metapod",
    )
    team_membership_factory(team=team, person=p1)
    team_membership_factory(team=team, person=p2)
    team_membership_factory(team=team, person=p3)
    team_membership_factory(team=team, person=p4, is_suspended=True)
    team_membership_factory(team=team, person=p5, ended_at=fake.past_date())
    assert team.members_emails() == {
        "pikachu@pirati.cz",
        "info@charmander.name",
        "bulbasaur@pokemon.jp",
    }


def test_save__denormalize_region_and_district(teams_set):
    assert teams_set["party"].region is None
    assert teams_set["party"].district is None
    assert teams_set["cf"].region is None
    assert teams_set["cf"].district is None
    assert teams_set["ks_a"].region is None
    assert teams_set["ks_a"].district is None
    assert teams_set["pks_a"].region == teams_set["ks_a"]
    assert teams_set["pks_a"].district is None
    assert teams_set["team_ks_a"].region == teams_set["ks_a"]
    assert teams_set["team_ks_a"].district is None
    assert teams_set["ms_a"].region == teams_set["ks_a"]
    assert teams_set["ms_a"].district is None
    assert teams_set["pms_a"].region == teams_set["ks_a"]
    assert teams_set["pms_a"].district == teams_set["ms_a"]
    assert teams_set["mf_a"].region == teams_set["ks_a"]
    assert teams_set["mf_a"].district == teams_set["ms_a"]


def test_save__shortcut_part__predefined(team_factory):
    team = team_factory(type=Team.PARTY, shortcut_part="wrong")
    assert team.shortcut_part == "PIR"


def test_save__shortcut_part__custom(team_factory):
    team = team_factory(type=Team.TEAM, shortcut_part="ACME")
    assert team.shortcut_part == "ACME"


@pytest.mark.parametrize(
    "name, expected",
    [
        ("cf", "CF"),
        ("ks_a", "KSA"),
        ("pks_a", "KSA-PKS"),
        ("ms_b", "KSB-MSB"),
        ("pms_b", "KSB-MSB-PMS"),
    ],
)
def test_make_shortcut(teams_set, name, expected):
    assert teams_set[name].make_shortcut() == expected


@pytest.mark.parametrize(
    "type, parent, shortcut_part, expected",
    [
        (Team.TEAM, "party", "LSD", "LSD"),
        (Team.RP, "cen", "wrong", "RP"),
        (Team.TEAM, "cen", "TNT", "TNT"),
        (Team.KS_VK, "pks_a", "wrong", "KSA-VK"),
        (Team.KS_TEAM, "ks_b", "LOL", "KSB-LOL"),
        (Team.MS_VV, "pms_b", "wrong", "KSB-MSB-VV"),
        (Team.MS_TEAM, "ms_a", "OMG", "KSA-MSA-OMG"),
    ],
)
def test_save__shortcut__root_level__predefined(
    team_factory, teams_set, type, parent, shortcut_part, expected
):
    team = team_factory(
        type=type, parent=teams_set[parent], shortcut_part=shortcut_part
    )
    assert team.shortcut == expected
