"""
Tests of model organization.Group
"""

import pytest

from ..config import AutoGroupConfig
from ..models import Group, Team

pytestmark = pytest.mark.django_db


def make_config(team_type, shortcut_part="test", name_format=None):
    return AutoGroupConfig(
        team_type=team_type,
        name_format=name_format,
        shortcut_part=shortcut_part,
        management=Group.AUTO,
        bound_roles=set(),
    )


def test_make_shortcut__under_party(teams_set):
    config = make_config(Team.PARTY, shortcut_part="sheeps")
    shortcut = Group.make_shortcut(config, teams_set["party"])
    assert shortcut == "pir_sheeps"


def test_make_shortcut__under_central(teams_set):
    config = make_config(Team.CF, shortcut_part="wolves")
    shortcut = Group.make_shortcut(config, teams_set["cf"])
    assert shortcut == "cen_cf_wolves"


def test_make_shortcut__under_region(teams_set):
    config = make_config(Team.PKS, shortcut_part="horses")
    shortcut = Group.make_shortcut(config, teams_set["pks_a"])
    assert shortcut == "ksa_pks_horses"


def test_make_shortcut__under_district(teams_set):
    config = make_config(Team.PMS, shortcut_part="bulls")
    shortcut = Group.make_shortcut(config, teams_set["pms_b"])
    assert shortcut == "ksb-msb_pms_bulls"


def test_make_shortcut__region(teams_set):
    config = make_config(Team.KS, shortcut_part="fishes")
    shortcut = Group.make_shortcut(config, teams_set["ks_a"])
    assert shortcut == "ksa_fishes"


def test_make_shortcut__district(teams_set):
    config = make_config(Team.MS, shortcut_part="birds")
    shortcut = Group.make_shortcut(config, teams_set["ms_b"])
    assert shortcut == "ksb-msb_birds"


def test_get_or_create__wrong_team_type(teams_set):
    config = make_config(Team.PKS)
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
def test_get_or_create__name(teams_set, name_format, expected):
    config = make_config(Team.PARTY, name_format=name_format)
    group, created = Group.get_or_create(config, teams_set["party"])
    assert group.name == expected


def test_get_or_create__created(teams_set):
    config = make_config(Team.PKS, shortcut_part="clenove", name_format="Předsednictvo")
    group, created = Group.get_or_create(config, teams_set["pks_a"])
    assert created
    assert group == Group.objects.get(
        config_key="pks_clenove",
        management=Group.AUTO,
        name="Předsednictvo",
        shortcut="ksa_pks_clenove",
        team=teams_set["pks_a"],
    )


def test_get_or_create__already_exists(teams_set):
    config = make_config(Team.PMS, shortcut_part="clenove", name_format="Masters")
    Group.get_or_create(config, teams_set["pms_b"])
    group, created = Group.get_or_create(config, teams_set["pms_b"])
    assert not created
    assert Group.objects.count() == 1
    assert group == Group.objects.get(
        config_key="pms_clenove",
        management=Group.AUTO,
        name="Masters",
        shortcut="ksb-msb_pms_clenove",
        team=teams_set["pms_b"],
    )
