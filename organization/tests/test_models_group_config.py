"""
Tests of model organization.GroupConfig
"""

import pytest

from ..config import (
    DISTRICT_NAME_PLACEHOLDER,
    DISTRICT_SHORTCUT_PLACEHOLDER,
    JSON_ANY,
    JSON_NO,
    REGION_NAME_PLACEHOLDER,
    REGION_SHORTCUT_PLACEHOLDER,
    TEAM_NAME_PLACEHOLDER,
    TEAM_SHORTCUT_PLACEHOLDER,
    MembershipCondition,
)
from ..models import Team, TeamMembership

pytestmark = pytest.mark.django_db


@pytest.fixture
def automock_group_config_refresh_groups():
    pass


def test_bound_roles__undefined(group_config_factory):
    group_config = group_config_factory(bound_roles_json=None)
    assert group_config.bound_roles == []


def test_bound_roles(group_config_factory):
    group_config = group_config_factory(
        bound_roles_json=[
            {
                "type": Team.Type.CF,
                "role": TeamMembership.Role.MEMBER,
                "shortcut": JSON_ANY,
                "is_suspended": JSON_NO,
            },
            {
                "type": Team.Type.DEPARTMENT,
                "role": TeamMembership.Role.HEAD,
                "shortcut": "AO",
                "is_suspended": JSON_ANY,
            },
        ]
    )
    assert group_config.bound_roles == [
        MembershipCondition(
            role=TeamMembership.Role.MEMBER,
            type=Team.Type.CF,
            shortcut=MembershipCondition.ANY,
            is_suspended=False,
        ),
        MembershipCondition(
            role=TeamMembership.Role.HEAD,
            type=Team.Type.DEPARTMENT,
            shortcut="AO",
            is_suspended=MembershipCondition.ANY,
        ),
    ]


def test_precondition_roles__undefined(group_config_factory):
    group_config = group_config_factory(precondition_roles_json=None)
    assert group_config.precondition_roles == []


def test_precondition_roles(group_config_factory):
    group_config = group_config_factory(
        precondition_roles_json=[
            {
                "type": Team.Type.DEPARTMENT,
                "role": TeamMembership.Role.DEPUTY_1,
                "shortcut": "XO",
                "is_suspended": JSON_ANY,
            },
            {
                "type": Team.Type.KF,
                "role": TeamMembership.Role.MEMBER,
                "shortcut": JSON_ANY,
                "is_suspended": JSON_NO,
            },
        ]
    )
    assert group_config.precondition_roles == [
        MembershipCondition(
            role=TeamMembership.Role.DEPUTY_1,
            type=Team.Type.DEPARTMENT,
            shortcut="XO",
            is_suspended=MembershipCondition.ANY,
        ),
        MembershipCondition(
            role=TeamMembership.Role.MEMBER,
            type=Team.Type.KF,
            shortcut=MembershipCondition.ANY,
            is_suspended=False,
        ),
    ]


def test_save__calls_refresh_groups_task(
    group_config_factory,
    mocker,
    django_capture_on_commit_callbacks,
    automock_group_config_refresh_groups,
):
    m_task = mocker.patch("organization.tasks.refresh_groups")
    with django_capture_on_commit_callbacks(execute=True):
        group_config_factory()
    m_task.delay.assert_called_once()


def test_make_name__constant(group_config_factory, team):
    group_config = group_config_factory(name_format="Champions")
    assert group_config.make_name(team) == "Champions"


@pytest.mark.parametrize(
    "team_id, expected",
    [
        ("cf", "Cool Celostátní fórum | CF |  |  |  | "),
        ("ks_a", "Cool KS A | KSA | KS A | KSA |  | "),
        ("ms_b", "Cool MS B | KSB-MSB | KS B | KSB | MS B | KSB-MSB"),
        ("koks_a", "Cool KoKS A | KSA-KoKS | KS A | KSA |  | "),
        (
            "team_ms_b",
            "Cool Team MS B | KSB-MSB-tmb1 | KS B | KSB | MS B | KSB-MSB",
        ),
    ],
)
def test_make_name__with_placeholders(
    group_config_factory, teams_extra, team_id, expected
):
    name_format = f"Cool {TEAM_NAME_PLACEHOLDER} | {TEAM_SHORTCUT_PLACEHOLDER} | {REGION_NAME_PLACEHOLDER} | {REGION_SHORTCUT_PLACEHOLDER} | {DISTRICT_NAME_PLACEHOLDER} | {DISTRICT_SHORTCUT_PLACEHOLDER}"
    group_config = group_config_factory(name_format=name_format)
    assert group_config.make_name(teams_extra[team_id]) == expected


def test_make_name__terminated_team(group_config_factory, team_factory):
    group_config = group_config_factory(name_format=f"{TEAM_NAME_PLACEHOLDER}")
    team = team_factory(name="Heroes", is_terminated=True)
    assert group_config.make_name(team) == "[zrušeno] Heroes"


def test_save__shortcut_part__lower(group_config_factory):
    group_config = group_config_factory(shortcut_part="BIG")
    assert group_config.shortcut_part == "big"


@pytest.mark.parametrize(
    "shortcut_part", ["_asd", "asd_", "a_b", "-asd", "asd-", "@a", "!cd"]
)
def test_save__shortcut_part__wrong(group_config_factory, shortcut_part):
    with pytest.raises(ValueError):
        group_config_factory(shortcut_part=shortcut_part)


def test_save__team_type_and_team(group_config_factory, team):
    with pytest.raises(ValueError):
        group_config_factory(team_type=Team.Type.TEAM, team=team)


def test_save__missing_team_type_or_team(group_config_factory):
    with pytest.raises(ValueError):
        group_config_factory(team_type=None, team=None)
