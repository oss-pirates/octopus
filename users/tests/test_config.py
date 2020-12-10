import pytest

from ..config import MembershipCondition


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
        (
            MembershipCondition(role="R", type="T"),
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
