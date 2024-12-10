"""
Tests of model organization.Group
"""

from unittest import mock

import pytest
from faker import Faker

from emails.models import EmailAccount

from ..config import TEAM_NAME_PLACEHOLDER
from ..models import Group, Team

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture
def automock_group_update_email_alias_targets():
    pass


def test_make_shortcut__under_party(teams_set, group_config_factory):
    config = group_config_factory(team_type=Team.Type.PARTY, shortcut_part="sheeps")
    shortcut = Group.make_shortcut(config, teams_set["party"])
    assert shortcut == "pir_sheeps"


def test_make_shortcut__under_central(teams_set, group_config_factory):
    config = group_config_factory(team_type=Team.Type.CF, shortcut_part="wolves")
    shortcut = Group.make_shortcut(config, teams_set["cf"])
    assert shortcut == "cen_cf_wolves"


def test_make_shortcut__under_region(teams_set, group_config_factory):
    config = group_config_factory(team_type=Team.Type.PKS, shortcut_part="horses")
    shortcut = Group.make_shortcut(config, teams_set["pks_a"])
    assert shortcut == "ksa_pks_horses"


def test_make_shortcut__under_district(teams_set, group_config_factory):
    config = group_config_factory(team_type=Team.Type.PMS, shortcut_part="bulls")
    shortcut = Group.make_shortcut(config, teams_set["pms_b"])
    assert shortcut == "ksb-msb_pms_bulls"


def test_make_shortcut__region(teams_set, group_config_factory):
    config = group_config_factory(team_type=Team.Type.KS, shortcut_part="fishes")
    shortcut = Group.make_shortcut(config, teams_set["ks_a"])
    assert shortcut == "ksa_fishes"


def test_make_shortcut__district(teams_set, group_config_factory):
    config = group_config_factory(team_type=Team.Type.MS, shortcut_part="birds")
    shortcut = Group.make_shortcut(config, teams_set["ms_b"])
    assert shortcut == "ksb-msb_birds"


def test_make_shortcut__no_shortcut(teams_extra, group_config_factory):
    config = group_config_factory(team_type=Team.Type.REGP, shortcut_part="")
    shortcut = Group.make_shortcut(config, teams_extra["regp"])
    assert shortcut == "cen_regp"


def test_make_shortcut__district_level_under_region(teams_extra, group_config_factory):
    config = group_config_factory(team_type=Team.Type.MS_CLUB, shortcut_part="rabbits")
    shortcut = Group.make_shortcut(config, teams_extra["ms_club_ks_a"])
    assert shortcut == "ksa_cluba1_rabbits"


def test_get_or_create__wrong_team_type(teams_set, group_config_factory):
    config = group_config_factory(team_type=Team.Type.PKS)
    with pytest.raises(ValueError):
        Group.get_or_create(config, teams_set["pms_a"])


def test_get_or_create__wrong_team(teams_set, group_config_factory):
    config = group_config_factory(team=teams_set["pms_b"], team_type=None)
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
def test_get_or_create__name(teams_set, group_config_factory, name_format, expected):
    config = group_config_factory(team_type=Team.Type.PARTY, name_format=name_format)
    group, created = Group.get_or_create(config, teams_set["party"])
    assert group.name == expected


@pytest.mark.parametrize("voting", [True, False])
def test_get_or_create__voting(teams_set, group_config_factory, voting):
    config = group_config_factory(
        team_type=Team.Type.PARTY, name_format="Lucky", voting=voting
    )
    group, created = Group.get_or_create(config, teams_set["party"])
    assert group.voting == voting


def test_get_or_create__created(teams_set, group_config_factory):
    config = group_config_factory(
        team_type=Team.Type.PKS, shortcut_part="clenove", name_format="Předsednictvo"
    )
    group, created = Group.get_or_create(config, teams_set["pks_a"])
    assert created
    assert group == Group.objects.get(
        config=config,
        management=Group.Management.AUTO,
        name="Předsednictvo",
        shortcut="ksa_pks_clenove",
        team=teams_set["pks_a"],
    )


def test_get_or_create__already_exists(teams_set, group_config_factory):
    config = group_config_factory(
        team_type=Team.Type.PMS, shortcut_part="clenove", name_format="Masters"
    )
    Group.get_or_create(config, teams_set["pms_b"])
    group, created = Group.get_or_create(config, teams_set["pms_b"])
    assert not created
    assert Group.objects.count() == 1
    assert group == Group.objects.get(
        config=config,
        management=Group.Management.AUTO,
        name="Masters",
        shortcut="ksb-msb_pms_clenove",
        team=teams_set["pms_b"],
    )


def test_update_name__team_name_change(group_config_factory, team_factory):
    team = team_factory(name="Potatoes")
    group_config = group_config_factory(name_format=f"Smart {TEAM_NAME_PLACEHOLDER}")
    group, _ = Group.get_or_create(group_config, team)
    team.name = "Oranges"
    with mock.patch.object(team, "_update_related_groups_names"):
        team.save()
    assert group.name == "Smart Potatoes"
    group.update_name()
    group.refresh_from_db(fields=["name"])
    assert group.name == "Smart Oranges"


def test_update_name__name_format_change(group_config_factory, team_factory):
    team = team_factory(name="Potatoes")
    group_config = group_config_factory(name_format=f"Smart {TEAM_NAME_PLACEHOLDER}")
    group, _ = Group.get_or_create(group_config, team)
    group_config.name_format = f"{TEAM_NAME_PLACEHOLDER} are good"
    group_config.save()
    assert group.name == "Smart Potatoes"
    group.update_name()
    group.refresh_from_db(fields=["name"])
    assert group.name == "Potatoes are good"


def test_update_name__no_change(group_config_factory, team_factory):
    team = team_factory(name="Potatoes")
    group_config = group_config_factory(name_format=f"Smart {TEAM_NAME_PLACEHOLDER}")
    group, _ = Group.get_or_create(group_config, team)
    with mock.patch.object(group, "save", side_effect=pytest.fail):
        group.update_name()
    assert group.name == "Smart Potatoes"


def test_update_name__no_config(group_factory, team_factory):
    team = team_factory(name="Potatoes")
    group = group_factory(team=team, config=None, name="Strawberries")
    team.name = "Oranges"
    team.save()
    with mock.patch.object(group, "save", side_effect=pytest.fail):
        group.update_name()
    assert group.name == "Strawberries"


def test_update_name__team_terminated(group_config_factory, team_factory):
    team = team_factory(name="Potatoes")
    group_config = group_config_factory(name_format=f"Smart {TEAM_NAME_PLACEHOLDER}")
    group, _ = Group.get_or_create(group_config, team)
    team.is_terminated = True
    with mock.patch.object(team, "_update_related_groups_names"):
        team.save()
    assert group.name == "Smart Potatoes"
    group.update_name()
    group.refresh_from_db(fields=["name"])
    assert group.name == "[zrušeno] Smart Potatoes"


def test_update_name__team_terminated__no_config(group_factory, team_factory):
    team = team_factory(name="Potatoes")
    group = group_factory(team=team, config=None, name="Strawberries")
    team.is_terminated = True
    with mock.patch.object(team, "_update_related_groups_names"):
        team.save()
    group.update_name()
    group.refresh_from_db(fields=["name"])
    assert group.name == "[zrušeno] Strawberries"


def test_update_name__already_terminated(group_factory, team_factory):
    team = team_factory(name="Potatoes", is_terminated=True)
    group = group_factory(team=team, config=None, name="[zrušeno] Strawberries")
    group.update_name()
    group.refresh_from_db(fields=["name"])
    assert group.name == "[zrušeno] Strawberries"


def test_update_name__team_not_terminated(group_config_factory, team_factory):
    team = team_factory(name="Potatoes", is_terminated=True)
    group_config = group_config_factory(name_format=f"Smart {TEAM_NAME_PLACEHOLDER}")
    group, _ = Group.get_or_create(group_config, team)
    assert group.name == "[zrušeno] Smart Potatoes"
    team.is_terminated = False
    with mock.patch.object(team, "_update_related_groups_names"):
        team.save()
    group.update_name()
    group.refresh_from_db(fields=["name"])
    assert group.name == "Smart Potatoes"


def test_update_name__team_not_terminated__no_config(group_factory, team_factory):
    team = team_factory(name="Potatoes", is_terminated=True)
    group = group_factory(team=team, config=None, name="[zrušeno] Strawberries")
    team.is_terminated = False
    with mock.patch.object(team, "_update_related_groups_names"):
        team.save()
    group.update_name()
    group.refresh_from_db(fields=["name"])
    assert group.name == "Strawberries"


def test_update_email_alias_targets(
    group,
    group_membership_factory,
    email_account_factory,
    settings,
    automock_group_update_email_alias_targets,
):
    email_account = email_account_factory(type=EmailAccount.Type.ALIAS, group=group)
    with mock.patch.object(group, "update_email_alias_targets"):
        gm1 = group_membership_factory(group=group)
        gm2 = group_membership_factory(group=group)
    email_account.refresh_from_db(fields=["alias_targets"])
    assert email_account.alias_targets == [settings.EMPTY_ALIAS_EMAIL]
    group.update_email_alias_targets()
    email_account.refresh_from_db(fields=["alias_targets"])
    assert set(email_account.alias_targets) == {
        gm1.person.registration_email,
        gm2.person.registration_email,
    }


def test_update_email_alias_targets__active_only(
    group,
    group_membership_factory,
    email_account_factory,
    automock_group_update_email_alias_targets,
):
    email_account = email_account_factory(
        type=EmailAccount.Type.ALIAS, group=group, is_active=False
    )
    with mock.patch.object(group, "update_email_alias_targets"):
        group_membership_factory(group=group)
        group_membership_factory(group=group)
    email_account.refresh_from_db(fields=["alias_targets"])
    assert not email_account.alias_targets
    group.update_email_alias_targets()
    email_account.refresh_from_db(fields=["alias_targets"])
    assert not email_account.alias_targets


def test_team_and_descendants_ids(group_factory, teams_set):
    group = group_factory(team=teams_set["ks_a"])
    expected = {
        teams_set["ks_a"].id,
        teams_set["kf_a"].id,
        teams_set["pks_a"].id,
        teams_set["ms_a"].id,
        teams_set["mf_a"].id,
        teams_set["pms_a"].id,
    }
    assert set(group.team_and_descendants_ids()) == expected
