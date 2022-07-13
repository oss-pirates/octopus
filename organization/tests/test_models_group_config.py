"""
Tests of model organization.GroupConfig
"""

import pytest

from ..config import JSON_ANY, JSON_NO, MembershipCondition
from ..models import Team, TeamMembership

pytestmark = pytest.mark.django_db


def test_bound_roles__undefined(group_config_factory):
    group_config = group_config_factory(bound_roles_json=None)
    assert group_config.bound_roles == []


def test_bound_roles(group_config_factory):
    group_config = group_config_factory(
        bound_roles_json=[
            {
                "role": TeamMembership.Role.MEMBER,
                "type": Team.Type.CF,
                "shortcut": JSON_ANY,
                "is_suspended": JSON_NO,
            },
            {
                "role": TeamMembership.Role.HEAD,
                "type": Team.Type.DEPARTMENT,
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
                "role": TeamMembership.Role.DEPUTY_1,
                "type": Team.Type.DEPARTMENT,
                "shortcut": "XO",
                "is_suspended": JSON_ANY,
            },
            {
                "role": TeamMembership.Role.MEMBER,
                "type": Team.Type.KF,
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
