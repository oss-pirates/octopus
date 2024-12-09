import pytest

pytestmark = pytest.mark.django_db


from ..config import TEAM_NAME_PLACEHOLDER
from ..models import Group, GroupMembership, TeamMembership
from ..tasks import refresh_groups


def test_refresh_groups__update_existing_groups_memberships(
    teams_set,
    group_config_cf,
    team_membership_factory,
):
    team = teams_set["cf"]
    group, _ = Group.get_or_create(group_config_cf, team)
    tm = team_membership_factory(team=team, role=TeamMembership.Role.MEMBER)
    for gm in GroupMembership.objects.all():
        gm.delete()

    result = refresh_groups.delay()
    assert result.get() == {"new_groups": []}

    assert GroupMembership.objects.filter(
        person=tm.person,
        group=group,
        is_auto=True,
        team_membership=tm,
    ).exists()


def test_refresh_groups__update_existing_groups_names(
    team_factory, group_config_factory, team_membership_factory
):
    team = team_factory(name="Apples")
    group_config = group_config_factory(
        name_format=f"{TEAM_NAME_PLACEHOLDER} are healthy"
    )
    group, _ = Group.get_or_create(group_config, team)
    group_config.name_format = f"Red {TEAM_NAME_PLACEHOLDER}"
    group_config.save()

    result = refresh_groups.delay()
    assert result.get() == {"new_groups": []}

    group.refresh_from_db(fields=["name"])
    assert group.name == "Red Apples"


def test_refresh_groups__create_new_groups(
    teams_set, group_config_cf, team_membership_factory, mocker
):
    team = teams_set["cf"]
    tm = team_membership_factory(team=team, role=TeamMembership.Role.MEMBER)
    for gm in GroupMembership.objects.all():
        gm.delete()
    for g in Group.objects.all():
        g.delete()

    result = refresh_groups.delay()
    assert result.get() == {"new_groups": ["Celostátní fórum"]}

    assert Group.objects.filter(config=group_config_cf, team=team).exists()
    assert GroupMembership.objects.filter(
        person=tm.person,
        group__team=team,
        is_auto=True,
        team_membership=tm,
    ).exists()
