"""
Tests of model organization.Team
"""

import pytest
from faker import Faker

from people.models import Person

from ..config import TEAM_NAME_PLACEHOLDER
from ..models import Group, Team, TeamMembership

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture(autouse=True)
def automock_update_related_groups_names():
    pass


@pytest.mark.parametrize(
    "type, level",
    [
        # namátkový check několika variant
        (Team.Type.CF, Team.Level.ROOT),
        (Team.Type.KF, Team.Level.REGION),
        (Team.Type.MF, Team.Level.DISTRICT),
    ],
)
def test_save_level(team_factory, type, level):
    team = team_factory(type=type)
    assert team.level == level


@pytest.mark.parametrize(
    "type, expected",
    [
        # namátkový check několika variant
        (Team.Type.PARTY, set()),
        (Team.Type.CF, {TeamMembership.Role.MEMBER}),
        (Team.Type.KF, {TeamMembership.Role.MEMBER, TeamMembership.Role.GUEST_MEMBER}),
        (Team.Type.KS, set()),
    ],
)
def test_available_roles(team_factory, type, expected):
    team = team_factory(type=type)
    assert isinstance(team.available_roles, dict)
    assert set(team.available_roles.keys()) == expected


def test_available_roles_choices(team):
    assert team.available_roles_choices == [
        (TeamMembership.Role.MEMBER, "člen/ka"),
        (TeamMembership.Role.HEAD, "vedoucí"),
        (TeamMembership.Role.DEPUTY_1, "zástupce/kyně vedoucího"),
        (TeamMembership.Role.ASSISTANT, "asistent/ka"),
        (TeamMembership.Role.GUEST_MEMBER, "spolupracovník/nice"),
        (TeamMembership.Role.CONTRACTOR, "dodavatel/ka"),
    ]


@pytest.mark.parametrize(
    "type, expected",
    [
        # namátkový check několika variant
        (Team.Type.PARTY, False),
        (Team.Type.CF, False),
        (Team.Type.KF, False),
        (Team.Type.KS, False),
        (Team.Type.PKS, True),
        (Team.Type.DEPARTMENT, True),
        (Team.Type.MS_TEAM, True),
    ],
)
def test_has_editable_members(team_factory, type, expected):
    team = team_factory(type=type)
    assert team.has_editable_members == expected


@pytest.mark.parametrize(
    "type, parent_type",
    [
        # namátkový check několika variant
        (Team.Type.CEN, Team.Type.PARTY),
        (Team.Type.CF, Team.Type.CEN),
        (Team.Type.RP, Team.Type.CEN),
        (Team.Type.KK, Team.Type.CEN),
        (Team.Type.PKS, Team.Type.KS),
        (Team.Type.PMS, Team.Type.MS),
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
        (Team.Type.CEN, Team.Type.PARTY),
        (Team.Type.CF, Team.Type.CEN),
        (Team.Type.RP, Team.Type.CEN),
        (Team.Type.KK, Team.Type.CEN),
        (Team.Type.PKS, Team.Type.KS),
        (Team.Type.PMS, Team.Type.MS),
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
        (Team.Type.KS, Team.Type.PARTY),
        (Team.Type.MS, Team.Type.KS),
        (Team.Type.TEAM, Team.Type.CF),
        (Team.Type.KS_TEAM, Team.Type.PKS),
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
    team = team_factory(type=Team.Type.KS, name="KS Boat")
    assert team.full_name() == "KS Boat"


def test_full_name__district(team_factory):
    parent = team_factory(type=Team.Type.KS, name="KS Boat")
    team = team_factory(type=Team.Type.MS, name="MS Below Deck", parent=parent)
    assert team.full_name() == "KS Boat – MS Below Deck"


def test_full_name__wrong_type(team_factory):
    team = team_factory(type=Team.Type.KF)
    with pytest.raises(NotImplementedError):
        team.full_name()


@pytest.mark.parametrize(
    "type, parent_type",
    [
        # namátkový check několika variant
        (Team.Type.KF, Team.Type.PARTY),
        (Team.Type.PMS, Team.Type.CF),
        (Team.Type.KK, Team.Type.KS),
        (Team.Type.MS_TEAM, Team.Type.KS),
    ],
)
def test_wrong_parent(team_factory, type, parent_type):
    parent = team_factory(type=parent_type)
    with pytest.raises(ValueError):
        team_factory(type=type, parent=parent)


def test_group_email__pks(team_factory):
    team = team_factory(type=Team.Type.PKS, name="PKS Žluťoučký kraj")
    assert team.group_email == "zlutouckykraj@pirati.cz"


def test_group_email__pms(team_factory):
    team = team_factory(type=Team.Type.PMS, name="PMS Ďábelské Ódy")
    assert team.group_email == "dabelskeody@pirati.cz"


def test_members_emails(
    team, person_factory, team_membership_factory, email_account_factory
):
    p1 = person_factory(
        status=Person.Status.MEMBER,
        registration_email="pikachu@pokemon.jp",
        contact_email=None,
        username="pikachu",
    )
    email_account_factory(person=p1, email="pikachu@pirati.cz")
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


def test_save__denormalize_region_and_district(teams_extra):
    assert teams_extra["party"].region is None
    assert teams_extra["party"].district is None
    assert teams_extra["cf"].region is None
    assert teams_extra["cf"].district is None
    assert teams_extra["ks_a"].region is None
    assert teams_extra["ks_a"].district is None
    assert teams_extra["pks_a"].region == teams_extra["ks_a"]
    assert teams_extra["pks_a"].district is None
    assert teams_extra["team_ks_a"].region == teams_extra["ks_a"]
    assert teams_extra["team_ks_a"].district is None
    assert teams_extra["ms_a"].region == teams_extra["ks_a"]
    assert teams_extra["ms_a"].district is None
    assert teams_extra["pms_a"].region == teams_extra["ks_a"]
    assert teams_extra["pms_a"].district == teams_extra["ms_a"]
    assert teams_extra["mf_a"].region == teams_extra["ks_a"]
    assert teams_extra["mf_a"].district == teams_extra["ms_a"]


def test_save__set_is_terminated_when_terminated_date(team_factory):
    team = team_factory(type=Team.Type.TEAM)
    assert not team.is_terminated
    team.terminated = fake.date()
    team.save()
    team.refresh_from_db(fields=["is_terminated"])
    assert team.is_terminated


def test_save__shortcut_part__predefined(team_factory):
    team = team_factory(type=Team.Type.PARTY, shortcut_part="wrong")
    assert team.shortcut_part == "PIR"


def test_save__shortcut_part__custom(team_factory):
    team = team_factory(type=Team.Type.TEAM, shortcut_part="ACME")
    assert team.shortcut_part == "ACME"


@pytest.mark.parametrize("shortcut_part", ["_asd", "asd_", "a_b", "@a", "!cd"])
def test_save__shortcut_part__wrong(team_factory, shortcut_part):
    with pytest.raises(ValueError):
        team_factory(type=Team.Type.TEAM, shortcut_part=shortcut_part)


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
        (Team.Type.TEAM, "party", "LSD", "LSD"),
        (Team.Type.RP, "cen", "wrong", "RP"),
        (Team.Type.TEAM, "cen", "TNT", "TNT"),
        (Team.Type.KS_VK, "pks_a", "wrong", "KSA-VK"),
        (Team.Type.KS_TEAM, "ks_b", "LOL", "KSB-LOL"),
        (Team.Type.MS_VV, "pms_b", "wrong", "KSB-MSB-VV"),
        (Team.Type.MS_TEAM, "ms_a", "OMG", "KSA-MSA-OMG"),
    ],
)
def test_save__shortcut__root_level__predefined(
    team_factory, teams_set, type, parent, shortcut_part, expected
):
    team = team_factory(
        type=type, parent=teams_set[parent], shortcut_part=shortcut_part
    )
    assert team.shortcut == expected


def test_save__update_related_groups_names(team_factory, group_config_factory):
    team = team_factory(name="Apples")
    group_config = group_config_factory(
        name_format=f"{TEAM_NAME_PLACEHOLDER} are healthy"
    )
    group, _ = Group.get_or_create(group_config, team)
    team.name = "Pears"
    team.save()
    group.refresh_from_db(fields=["name"])
    assert group.name == "Pears are healthy"
