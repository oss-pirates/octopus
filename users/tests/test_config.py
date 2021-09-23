import pytest
from django.db.models import Q

from organization.models import Team, TeamMembership
from people.models import Person

from ..config import GROUPS, GroupConfig, MembershipCondition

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


def test_group_config__filter_fields(mocker):
    config = GroupConfig(name="test", permissions=[], bound_roles=set(), table_column=0)
    mocker.patch(
        "users.config.get_fields", return_value={"username", "first_name", "last_name"}
    )
    fieldsets = ["username", "email", "first_name", "last_name", "secret_id"]
    expected = ["username", "first_name", "last_name"]
    assert config.filter_fields(Person, fieldsets) == expected


def test_group_config__filter_fields__restricted_fields(mocker):
    config = GroupConfig(name="test", permissions=[], bound_roles=set(), table_column=0)
    mocker.patch(
        "users.config.get_fields",
        return_value={"username", "first_name", "last_name", "email"},
    )
    fieldsets = ["username", "email", "first_name", "last_name", "secret_id"]
    restricted_fields = ["email", "first_name"]
    expected = ["username", "last_name"]
    assert config.filter_fields(Person, fieldsets, restricted_fields) == expected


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


def test_group_config__filter_fieldsets__restricted_fields(mocker):
    config = GroupConfig(name="test", permissions=[], bound_roles=set(), table_column=0)
    mocker.patch(
        "users.config.get_fields",
        return_value={"username", "first_name", "last_name", "email"},
    )
    fieldsets = [
        (None, {"fields": ("username", "email")}),
        ("name", {"fields": ("first_name", "last_name"), "classes": ("collapse",)}),
        ("system", {"fields": ("secret_id",)}),
    ]
    restricted_fields = ("last_name", "email")
    expected = [
        (None, {"fields": ("username",)}),
        ("name", {"fields": ("first_name",), "classes": ("collapse",)}),
    ]
    assert config.filter_fieldsets(Person, fieldsets, restricted_fields) == expected


def test_group_config__cant_limit_by_both_region_and_district():
    with pytest.raises(ValueError):
        GroupConfig(
            name="n",
            permissions=[],
            bound_roles=set(),
            table_column=0,
            limit_by_region=True,
            limit_by_district=True,
        )


def test_group_config__get_user_regions(user, team_factory, team_membership_factory):
    ks1 = team_factory(type=Team.KS)
    kf1 = team_factory(type=Team.KF, parent=ks1)
    pks1 = team_factory(type=Team.PKS, parent=kf1)
    team_membership_factory(person=user.person, team=pks1, role=TeamMembership.HEAD)
    ks2 = team_factory(type=Team.KS)
    kf2 = team_factory(type=Team.KF, parent=ks2)
    team4 = team_factory(type=Team.KS_TEAM, parent=kf2)
    team_membership_factory(person=user.person, team=team4, role=TeamMembership.MEMBER)
    config = GROUPS["Člen PKS"]
    assert set(config.get_user_regions(user)) == {ks1}


def test_group_config__get_user_regions__no_duplications_in_result(
    user, team_factory, team_membership_factory
):
    ks = team_factory(type=Team.KS)
    kf = team_factory(type=Team.KF, parent=ks)
    pks = team_factory(type=Team.PKS, parent=kf)
    team_membership_factory(person=user.person, team=pks, role=TeamMembership.HEAD)
    team_membership_factory(person=user.person, team=pks, role=TeamMembership.DEPUTY_1)
    config = GROUPS["Člen PKS"]
    assert list(config.get_user_regions(user)) == [ks]


def test_group_config__get_user_regions__only_for_limit_by_region(user):
    config = GROUPS["Člen PMS"]
    with pytest.raises(RuntimeError):
        config.get_user_regions(user)


def test_group_config__get_user_districts(user, team_factory, team_membership_factory):
    ms1 = team_factory(type=Team.MS)
    mf1 = team_factory(type=Team.MF, parent=ms1)
    pms1 = team_factory(type=Team.PMS, parent=mf1)
    team_membership_factory(person=user.person, team=pms1, role=TeamMembership.HEAD)
    ms2 = team_factory(type=Team.MS)
    mf2 = team_factory(type=Team.MF, parent=ms2)
    team2 = team_factory(type=Team.MS_TEAM, parent=mf2)
    team_membership_factory(person=user.person, team=team2, role=TeamMembership.MEMBER)
    config = GROUPS["Člen PMS"]
    assert set(config.get_user_districts(user)) == {ms1}


def test_group_config__get_user_districts__no_duplications_in_result(
    user, team_factory, team_membership_factory
):
    ms = team_factory(type=Team.MS)
    mf = team_factory(type=Team.MF, parent=ms)
    pms = team_factory(type=Team.PMS, parent=mf)
    team_membership_factory(person=user.person, team=pms, role=TeamMembership.HEAD)
    team_membership_factory(person=user.person, team=pms, role=TeamMembership.DEPUTY_1)
    config = GROUPS["Člen PMS"]
    assert list(config.get_user_districts(user)) == [ms]


def test_group_config__get_user_districts__only_for_limit_by_district(user):
    config = GROUPS["Člen PKS"]
    with pytest.raises(RuntimeError):
        config.get_user_districts(user)
