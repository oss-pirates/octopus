import pytest
from django.db.models import Q
from faker import Faker

from organization.models import TeamMembership
from people.models import Person

from ..config import (
    DA,
    GROUPS,
    MODEL_CHANGE_RESTRICTIONS,
    MODEL_PROCESS_RESTRICTIONS,
    MODEL_VIEW_RESTRICTIONS,
    RA,
    RO,
    A,
    AuthGroupConfig,
    MembershipCondition,
)

pytestmark = pytest.mark.django_db

fake = Faker()

dummy_gconfig = AuthGroupConfig(
    name="Dummy", table_column=0, permissions=[], bound_roles=set()
)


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
    config = AuthGroupConfig(
        name="test", permissions=[], bound_roles=set(), table_column=0
    )
    mocker.patch(
        "users.config.get_fields", return_value={"username", "first_name", "last_name"}
    )
    fieldsets = ["username", "email", "first_name", "last_name", "secret_id"]
    expected = ["username", "first_name", "last_name"]
    assert config.filter_fields(Person, fieldsets) == expected


def test_group_config__filter_fields__restricted_fields(mocker):
    config = AuthGroupConfig(
        name="test", permissions=[], bound_roles=set(), table_column=0
    )
    mocker.patch(
        "users.config.get_fields",
        return_value={"username", "first_name", "last_name", "email"},
    )
    fieldsets = ["username", "email", "first_name", "last_name", "secret_id"]
    restricted_fields = ["email", "first_name"]
    expected = ["username", "last_name"]
    assert config.filter_fields(Person, fieldsets, restricted_fields) == expected


def test_group_config__filter_fieldsets(mocker):
    config = AuthGroupConfig(
        name="test", permissions=[], bound_roles=set(), table_column=0
    )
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
    config = AuthGroupConfig(
        name="test", permissions=[], bound_roles=set(), table_column=0
    )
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


def test_group_config__get_user_regions__pks(user, teams_set, team_membership_factory):
    team_membership_factory(
        person=user.person, team=teams_set["pks_a"], role=TeamMembership.HEAD
    )
    team_membership_factory(
        person=user.person, team=teams_set["team_ks_b"], role=TeamMembership.MEMBER
    )
    config = GROUPS["Člen PKS"]
    assert set(config.get_user_regions(user)) == {teams_set["ks_a"]}


def test_group_config__get_user_regions__koks(user, teams_set, team_membership_factory):
    team_membership_factory(
        person=user.person, team=teams_set["koks_b"], role=TeamMembership.MEMBER
    )
    team_membership_factory(
        person=user.person, team=teams_set["team_ks_a"], role=TeamMembership.MEMBER
    )
    config = GROUPS["KoKs"]
    assert set(config.get_user_regions(user)) == {teams_set["ks_b"]}


def test_group_config__get_user_regions__pms(user, teams_set, team_membership_factory):
    team_membership_factory(
        person=user.person, team=teams_set["pms_a"], role=TeamMembership.HEAD
    )
    team_membership_factory(
        person=user.person, team=teams_set["team_ks_b"], role=TeamMembership.MEMBER
    )
    config = GROUPS["Člen PMS"]
    assert set(config.get_user_regions(user)) == {teams_set["ks_a"]}


def test_group_config__get_user_regions__no_duplications_in_result(
    user, teams_set, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=teams_set["pks_a"], role=TeamMembership.HEAD
    )
    team_membership_factory(
        person=user.person, team=teams_set["pks_a"], role=TeamMembership.DEPUTY_1
    )
    config = GROUPS["Člen PKS"]
    assert list(config.get_user_regions(user)) == [teams_set["ks_a"]]


def test_group_config__get_user_regions__ignore_past_membership(
    user, teams_set, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=teams_set["pks_a"], role=TeamMembership.HEAD
    )
    team_membership_factory(
        person=user.person,
        team=teams_set["pks_b"],
        role=TeamMembership.HEAD,
        ended_at=fake.past_date(),
    )
    config = GROUPS["Člen PKS"]
    assert set(config.get_user_regions(user)) == {teams_set["ks_a"]}


def test_group_config__get_user_regions__only_for_can_be_limited_by_region(user):
    config = GROUPS["Správce AO"]
    with pytest.raises(RuntimeError):
        config.get_user_regions(user)


def test_group_config__get_user_districts(user, teams_set, team_membership_factory):
    team_membership_factory(
        person=user.person, team=teams_set["pms_a"], role=TeamMembership.HEAD
    )
    team_membership_factory(
        person=user.person, team=teams_set["team_ms_b"], role=TeamMembership.MEMBER
    )
    config = GROUPS["Člen PMS"]
    assert set(config.get_user_districts(user)) == {teams_set["ms_a"]}


def test_group_config__get_user_districts__no_duplications_in_result(
    user, teams_set, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=teams_set["pms_a"], role=TeamMembership.HEAD
    )
    team_membership_factory(
        person=user.person, team=teams_set["pms_a"], role=TeamMembership.DEPUTY_1
    )
    config = GROUPS["Člen PMS"]
    assert list(config.get_user_districts(user)) == [teams_set["ms_a"]]


def test_group_config__get_user_districts__ignore_past_membership(
    user, teams_set, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=teams_set["pms_a"], role=TeamMembership.HEAD
    )
    team_membership_factory(
        person=user.person,
        team=teams_set["pms_b"],
        role=TeamMembership.HEAD,
        ended_at=fake.past_date(),
    )
    config = GROUPS["Člen PMS"]
    assert set(config.get_user_districts(user)) == {teams_set["ms_a"]}


def test_group_config__get_user_districts__only_for_can_be_limited_by_district(user):
    config = GROUPS["Člen PKS"]
    with pytest.raises(RuntimeError):
        config.get_user_districts(user)


@pytest.mark.parametrize(
    "table_value, expected",
    [(A, False), (RA, True), (RO, False), (DA, False)],
)
def test_limit_view_by_region(table_value, expected, mocker):
    mocker.patch.dict(MODEL_VIEW_RESTRICTIONS, {"Model": [table_value]})
    assert dummy_gconfig.limit_view_by_region("Model") == expected


@pytest.mark.parametrize(
    "table_value, expected",
    [(A, False), (RA, False), (RO, True), (DA, False)],
)
def test_limit_view_by_region_only(table_value, expected, mocker):
    mocker.patch.dict(MODEL_VIEW_RESTRICTIONS, {"Model": [table_value]})
    assert dummy_gconfig.limit_view_by_region_only("Model") == expected


@pytest.mark.parametrize(
    "table_value, expected",
    [(A, False), (RA, False), (RO, False), (DA, True)],
)
def test_limit_view_by_district(table_value, expected, mocker):
    mocker.patch.dict(MODEL_VIEW_RESTRICTIONS, {"Model": [table_value]})
    assert dummy_gconfig.limit_view_by_district("Model") == expected


@pytest.mark.parametrize(
    "table_value, expected",
    [(A, False), (RA, True), (RO, False), (DA, False)],
)
def test_limit_change_by_region(table_value, expected, mocker):
    mocker.patch.dict(MODEL_CHANGE_RESTRICTIONS, {"Model": [table_value]})
    assert dummy_gconfig.limit_change_by_region("Model") == expected


@pytest.mark.parametrize(
    "table_value, expected",
    [(A, False), (RA, False), (RO, True), (DA, False)],
)
def test_limit_change_by_region_only(table_value, expected, mocker):
    mocker.patch.dict(MODEL_CHANGE_RESTRICTIONS, {"Model": [table_value]})
    assert dummy_gconfig.limit_change_by_region_only("Model") == expected


@pytest.mark.parametrize(
    "table_value, expected",
    [(A, False), (RA, False), (RO, False), (DA, True)],
)
def test_limit_change_by_district(table_value, expected, mocker):
    mocker.patch.dict(MODEL_CHANGE_RESTRICTIONS, {"Model": [table_value]})
    assert dummy_gconfig.limit_change_by_district("Model") == expected


@pytest.mark.parametrize(
    "table_value, expected",
    [(A, False), (RA, True), (RO, False), (DA, False)],
)
def test_limit_process_by_region(table_value, expected, mocker):
    mocker.patch.dict(MODEL_PROCESS_RESTRICTIONS, {"Model": [table_value]})
    assert dummy_gconfig.limit_process_by_region("Model") == expected


@pytest.mark.parametrize(
    "table_value, expected",
    [(A, False), (RA, False), (RO, True), (DA, False)],
)
def test_limit_process_by_region_only(table_value, expected, mocker):
    mocker.patch.dict(MODEL_PROCESS_RESTRICTIONS, {"Model": [table_value]})
    assert dummy_gconfig.limit_process_by_region_only("Model") == expected


@pytest.mark.parametrize(
    "table_value, expected",
    [(A, False), (RA, False), (RO, False), (DA, True)],
)
def test_limit_process_by_district(table_value, expected, mocker):
    mocker.patch.dict(MODEL_PROCESS_RESTRICTIONS, {"Model": [table_value]})
    assert dummy_gconfig.limit_process_by_district("Model") == expected
