"""
Tests of model organization.GroupConfig
"""

import pytest

from ..config import JSON_ANY, JSON_NO, TEAM_NAME_PLACEHOLDER, MembershipCondition
from ..models import Team, TeamMembership

pytestmark = pytest.mark.django_db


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


def test_save__calls_refresh_groups_task(group_config_factory, mocker):
    m_task = mocker.patch("organization.tasks.refresh_groups")
    group_config_factory()
    m_task.delay.assert_called_once()


def test_make_name__with_team_name(group_config_factory):
    group_config = group_config_factory(name_format=f"Cool {TEAM_NAME_PLACEHOLDER} Bro")
    assert group_config.make_name("Story") == "Cool Story Bro"


def test_make_name__constant(group_config_factory):
    group_config = group_config_factory(name_format="Champions")
    assert group_config.make_name("Potatoes") == "Champions"
