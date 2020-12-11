import pytest

from people.models import Person

from ..config import GroupConfig, MembershipCondition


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


def test_group_config__filter_fieldsets(mocker):
    config = GroupConfig(name="test", permissions=[], bound_roles=set(), table_column=0)
    mocker.patch(
        "users.config.get_fields", return_value={"username", "first_name", "last_name"}
    )
    fieldsets = [
        (None, {"fields": ("username", "email")}),
        ("name", {"fields": ("first_name", "last_name"), "classes": ("collapse",)}),
        ("system", {"fields": ("secret_id",)}),
    ]
    expected = [
        (None, {"fields": ("username",)}),
        ("name", {"fields": ("first_name", "last_name"), "classes": ("collapse",)}),
    ]
    assert config.filter_fieldsets(Person, fieldsets) == expected
