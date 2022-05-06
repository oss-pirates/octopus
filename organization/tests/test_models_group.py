"""
Tests of model organization.Group
"""

import pytest
from faker import Faker

from ..config import AUTO_GROUP_CONFIGS, AutoGroupConfig
from ..models import Group, GroupMembership, Team, TeamMembership

pytestmark = pytest.mark.django_db

fake = Faker()


def make_config(team_type, shortcut_part="test", name_format=None, voting=False):
    return AutoGroupConfig(
        key=f"{team_type}_{shortcut_part}",
        team_type=team_type,
        name_format=name_format,
        shortcut_part=shortcut_part,
        management=Group.Management.AUTO,
        bound_roles=set(),
        voting=voting,
    )


def test_make_shortcut__under_party(teams_set):
    config = make_config(Team.Type.PARTY, shortcut_part="sheeps")
    shortcut = Group.make_shortcut(config, teams_set["party"])
    assert shortcut == "pir_sheeps"


def test_make_shortcut__under_central(teams_set):
    config = make_config(Team.Type.CF, shortcut_part="wolves")
    shortcut = Group.make_shortcut(config, teams_set["cf"])
    assert shortcut == "cen_cf_wolves"


def test_make_shortcut__under_region(teams_set):
    config = make_config(Team.Type.PKS, shortcut_part="horses")
    shortcut = Group.make_shortcut(config, teams_set["pks_a"])
    assert shortcut == "ksa_pks_horses"


def test_make_shortcut__under_district(teams_set):
    config = make_config(Team.Type.PMS, shortcut_part="bulls")
    shortcut = Group.make_shortcut(config, teams_set["pms_b"])
    assert shortcut == "ksb-msb_pms_bulls"


def test_make_shortcut__region(teams_set):
    config = make_config(Team.Type.KS, shortcut_part="fishes")
    shortcut = Group.make_shortcut(config, teams_set["ks_a"])
    assert shortcut == "ksa_fishes"


def test_make_shortcut__district(teams_set):
    config = make_config(Team.Type.MS, shortcut_part="birds")
    shortcut = Group.make_shortcut(config, teams_set["ms_b"])
    assert shortcut == "ksb-msb_birds"


def test_make_shortcut__no_shortcut(teams_set):
    config = make_config(Team.Type.REGP, shortcut_part="")
    shortcut = Group.make_shortcut(config, teams_set["regp"])
    assert shortcut == "cen_regp"


def test_get_or_create__wrong_team_type(teams_set):
    config = make_config(Team.Type.PKS)
    with pytest.raises(ValueError):
        Group.get_or_create(config, teams_set["pms_a"])


@pytest.mark.parametrize(
    "name_format, expected",
    [
        ("Trolls", "Trolls"),
        ("Happy {team_name}", "Happy Party"),
        ("{team_name} hard", "Party hard"),
    ],
)
def test_get_or_create__name(teams_set, name_format, expected, mocker):
    config = make_config(Team.Type.PARTY, name_format=name_format)
    mocker.patch.dict(AUTO_GROUP_CONFIGS, {"party_test": config})
    group, created = Group.get_or_create(config, teams_set["party"])
    assert group.name == expected


@pytest.mark.parametrize("voting", [True, False])
def test_get_or_create__voting(teams_set, voting, mocker):
    config = make_config(Team.Type.PARTY, name_format="Lucky", voting=voting)
    mocker.patch.dict(AUTO_GROUP_CONFIGS, {"party_test": config})
    group, created = Group.get_or_create(config, teams_set["party"])
    assert group.voting == voting


def test_get_or_create__created(teams_set):
    config = make_config(
        Team.Type.PKS, shortcut_part="clenove", name_format="Předsednictvo"
    )
    group, created = Group.get_or_create(config, teams_set["pks_a"])
    assert created
    assert group == Group.objects.get(
        config_key="pks_clenove",
        management=Group.Management.AUTO,
        name="Předsednictvo",
        shortcut="ksa_pks_clenove",
        team=teams_set["pks_a"],
    )


def test_get_or_create__already_exists(teams_set):
    config = make_config(Team.Type.PMS, shortcut_part="clenove", name_format="Masters")
    Group.get_or_create(config, teams_set["pms_b"])
    group, created = Group.get_or_create(config, teams_set["pms_b"])
    assert not created
    assert Group.objects.count() == 1
    assert group == Group.objects.get(
        config_key="pms_clenove",
        management=Group.Management.AUTO,
        name="Masters",
        shortcut="ksb-msb_pms_clenove",
        team=teams_set["pms_b"],
    )


def test_get_or_create__created__creates_memberships(
    teams_set, team_membership_factory
):
    config = AUTO_GROUP_CONFIGS["cf_clenove"]
    team = teams_set["cf"]
    tm = team_membership_factory(team=team, role=TeamMembership.Role.MEMBER)
    Group.objects.all().delete()

    group, created = Group.get_or_create(config, teams_set["cf"])

    assert created
    assert GroupMembership.objects.filter(
        person=tm.person,
        group=group,
        is_auto=True,
        team_membership=tm,
    ).exists()


def test_update_auto_memberships__create_memberships(
    teams_set, team_membership_factory
):
    config = AUTO_GROUP_CONFIGS["cf_clenove"]
    team = teams_set["cf"]
    group, _ = Group.get_or_create(config, teams_set["cf"])
    tm1 = team_membership_factory(team=team, role=TeamMembership.Role.MEMBER)
    tm2 = team_membership_factory(
        team=team,
        role=TeamMembership.Role.MEMBER,
        started_at=fake.past_date(),
        ended_at=fake.future_date(),
    )
    tm3 = team_membership_factory(
        team=team, role=TeamMembership.Role.MEMBER, is_suspended=True
    )
    tm4 = team_membership_factory(
        team=team, role=TeamMembership.Role.MEMBER, ended_at=fake.past_date()
    )
    tm5 = team_membership_factory(
        team=team, role=TeamMembership.Role.MEMBER, started_at=fake.future_date()
    )
    for gm in GroupMembership.objects.all():
        gm.delete()

    group.update_auto_memberships()

    assert GroupMembership.objects.filter(
        person=tm1.person,
        group=group,
        is_auto=True,
        team_membership=tm1,
    ).exists()
    assert GroupMembership.objects.filter(
        person=tm2.person,
        group=group,
        is_auto=True,
        team_membership=tm2,
    ).exists()
    assert not GroupMembership.objects.filter(person=tm3.person, group=group).exists()
    assert not GroupMembership.objects.filter(person=tm4.person, group=group).exists()
    assert not GroupMembership.objects.filter(person=tm5.person, group=group).exists()


def test_update_auto_memberships__clean_memberships(teams_set, team_membership_factory):
    config = AUTO_GROUP_CONFIGS["cf_clenove"]
    team = teams_set["cf"]
    group, _ = Group.get_or_create(config, teams_set["cf"])
    tm1 = team_membership_factory(team=team, role=TeamMembership.Role.MEMBER)
    tm2 = team_membership_factory(
        team=team, role=TeamMembership.Role.MEMBER, started_at=fake.future_date()
    )
    tm3 = team_membership_factory(
        team=team, role=TeamMembership.Role.MEMBER, ended_at=fake.past_date()
    )
    tm4 = team_membership_factory(
        team=team, role=TeamMembership.Role.MEMBER, is_suspended=True
    )
    GroupMembership.objects.create(
        group=group, person=tm2.person, is_auto=True, team_membership=tm2
    )
    GroupMembership.objects.create(
        group=group, person=tm3.person, is_auto=True, team_membership=tm3
    )
    GroupMembership.objects.create(
        group=group, person=tm4.person, is_auto=True, team_membership=tm4
    )

    group.update_auto_memberships()

    assert GroupMembership.objects.filter(
        person=tm1.person,
        group=group,
        is_auto=True,
        team_membership=tm1,
    ).exists()
    assert not GroupMembership.objects.filter(person=tm2.person, group=group).exists()
    assert not GroupMembership.objects.filter(person=tm3.person, group=group).exists()
    assert not GroupMembership.objects.filter(person=tm4.person, group=group).exists()


def test_config(mocker, teams_set):
    config = make_config(Team.Type.PARTY, name_format="Test")
    mocker.patch.dict(AUTO_GROUP_CONFIGS, {"party_test": config})
    group, created = Group.get_or_create(config, teams_set["party"])
    assert group.config == config
