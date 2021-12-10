import pytest
from django.db.models import Q

from ..config import MembershipCondition

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "first, second",
    [
        (
            MembershipCondition(role="R", type="T"),
            MembershipCondition(role="R", type="T"),
        ),
        (
            MembershipCondition(role="R", shortcut="S"),
            MembershipCondition(role="R", shortcut="S"),
        ),
        (
            MembershipCondition(role="R", type="T", shortcut="S"),
            MembershipCondition(role="R", type="T", shortcut="S"),
        ),
        (
            MembershipCondition(role="R", type="T", shortcut="S"),
            MembershipCondition(role="R", type="T"),
        ),
        (
            MembershipCondition(role="R", type="T", shortcut="S"),
            MembershipCondition(role="R", shortcut="S"),
        ),
    ],
)
def test_membership_condition__equal(first, second):
    assert first == second
    assert second == first


@pytest.mark.parametrize(
    "first, second",
    [
        (
            MembershipCondition(role="R", type="T"),
            MembershipCondition(role="R", type="X"),
        ),
        (
            MembershipCondition(role="R", type="T"),
            MembershipCondition(role="X", type="T"),
        ),
        (
            MembershipCondition(role="R", shortcut="S"),
            MembershipCondition(role="R", shortcut="X"),
        ),
        (
            MembershipCondition(role="R", shortcut="S"),
            MembershipCondition(role="X", shortcut="S"),
        ),
        (
            MembershipCondition(role="R", type="T", shortcut="S"),
            MembershipCondition(role="X", type="T", shortcut="S"),
        ),
        (
            MembershipCondition(role="R", type="T", shortcut="S"),
            MembershipCondition(role="R", type="X", shortcut="S"),
        ),
        (
            MembershipCondition(role="R", type="T", shortcut="S"),
            MembershipCondition(role="R", type="T", shortcut="X"),
        ),
        (
            MembershipCondition(role="R", type="T", shortcut="S"),
            MembershipCondition(role="R", type="X"),
        ),
        (
            MembershipCondition(role="R", type="T", shortcut="S"),
            MembershipCondition(role="R", shortcut="X"),
        ),
    ],
)
def test_membership_condition__not_equal(first, second):
    assert first != second
    assert second != first


def test_membership_condition__mismatch():
    first = (MembershipCondition(role="R", type="T"),)
    second = (MembershipCondition(role="R", shortcut="S"),)
    with pytest.raises(ValueError):
        assert first == second
    with pytest.raises(ValueError):
        assert second == first


@pytest.mark.parametrize(
    "condition, expected",
    [
        (MembershipCondition(role="A"), Q(role="A")),
        (MembershipCondition(role="B", type="X"), Q(role="B", team__type="X")),
        (MembershipCondition(role="C", shortcut="Y"), Q(role="C", team__shortcut="Y")),
        (
            MembershipCondition(role="D", type="T", shortcut="Z"),
            Q(role="D", team__type="T", team__shortcut="Z"),
        ),
    ],
)
def test_membership_condition__as_q(condition, expected):
    assert condition.as_q() == expected
