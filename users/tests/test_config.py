import pytest
from faker import Faker

from organization.models import TeamMembership
from people.models import Person

from ..config import (
    AUTH_GROUPS,
    DA,
    GROUP_NAME_ADMIN_AO,
    GROUP_NAME_KOKS,
    GROUP_NAME_PKS,
    GROUP_NAME_PMS,
    MODEL_CHANGE_RESTRICTIONS,
    MODEL_PROCESS_RESTRICTIONS,
    MODEL_VIEW_RESTRICTIONS,
    RA,
    RO,
    A,
    AuthGroupConfig,
)

pytestmark = pytest.mark.django_db

fake = Faker()

dummy_gconfig = AuthGroupConfig(
    name="Dummy", table_column=0, permissions=[], bound_roles=set()
)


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


def test_group_config__get_user_regions__pks(
    user, teams_extra, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=teams_extra["pks_a"], role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user.person,
        team=teams_extra["team_ks_b"],
        role=TeamMembership.Role.MEMBER,
    )
    config = AUTH_GROUPS[GROUP_NAME_PKS]
    assert set(config.get_user_regions(user)) == {teams_extra["ks_a"]}


def test_group_config__get_user_regions__koks(
    user, teams_extra, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=teams_extra["koks_b"], role=TeamMembership.Role.MEMBER
    )
    team_membership_factory(
        person=user.person,
        team=teams_extra["team_ks_a"],
        role=TeamMembership.Role.MEMBER,
    )
    config = AUTH_GROUPS[GROUP_NAME_KOKS]
    assert set(config.get_user_regions(user)) == {teams_extra["ks_b"]}


def test_group_config__get_user_regions__pms(
    user, teams_extra, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=teams_extra["pms_a"], role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user.person,
        team=teams_extra["team_ks_b"],
        role=TeamMembership.Role.MEMBER,
    )
    config = AUTH_GROUPS[GROUP_NAME_PMS]
    assert set(config.get_user_regions(user)) == {teams_extra["ks_a"]}


def test_group_config__get_user_regions__no_duplications_in_result(
    user, teams_set, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user.person, team=teams_set["pks_a"], role=TeamMembership.Role.DEPUTY_1
    )
    config = AUTH_GROUPS[GROUP_NAME_PKS]
    assert list(config.get_user_regions(user)) == [teams_set["ks_a"]]


def test_group_config__get_user_regions__ignore_past_membership(
    user, teams_set, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user.person,
        team=teams_set["pks_b"],
        role=TeamMembership.Role.HEAD,
        ended_at=fake.past_date(),
    )
    config = AUTH_GROUPS[GROUP_NAME_PKS]
    assert set(config.get_user_regions(user)) == {teams_set["ks_a"]}


def test_group_config__get_user_regions__only_for_can_be_limited_by_region(user):
    config = AUTH_GROUPS[GROUP_NAME_ADMIN_AO]
    with pytest.raises(RuntimeError):
        config.get_user_regions(user)


def test_group_config__get_user_districts(user, teams_extra, team_membership_factory):
    team_membership_factory(
        person=user.person, team=teams_extra["pms_a"], role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user.person,
        team=teams_extra["team_ms_b"],
        role=TeamMembership.Role.MEMBER,
    )
    config = AUTH_GROUPS[GROUP_NAME_PMS]
    assert set(config.get_user_districts(user)) == {teams_extra["ms_a"]}


def test_group_config__get_user_districts__no_duplications_in_result(
    user, teams_set, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=teams_set["pms_a"], role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user.person, team=teams_set["pms_a"], role=TeamMembership.Role.DEPUTY_1
    )
    config = AUTH_GROUPS[GROUP_NAME_PMS]
    assert list(config.get_user_districts(user)) == [teams_set["ms_a"]]


def test_group_config__get_user_districts__ignore_past_membership(
    user, teams_set, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=teams_set["pms_a"], role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user.person,
        team=teams_set["pms_b"],
        role=TeamMembership.Role.HEAD,
        ended_at=fake.past_date(),
    )
    config = AUTH_GROUPS[GROUP_NAME_PMS]
    assert set(config.get_user_districts(user)) == {teams_set["ms_a"]}


def test_group_config__get_user_districts__only_for_can_be_limited_by_district(user):
    config = AUTH_GROUPS[GROUP_NAME_PKS]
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
