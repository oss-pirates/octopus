import pytest
from django.contrib.auth.models import Group as AuthGroup
from faker import Faker

from organization.models import TeamMembership

from ..config import AUTH_GROUPS, GROUP_NAME_PKS, GROUP_NAME_PMS
from ..models import User

pytestmark = pytest.mark.django_db

faker = Faker()


def test_user__get_active_group(user):
    group = AuthGroup.objects.first()
    user.groups.set([group])
    assert user.get_active_group() == group


def test_user__get_active_group__does_not_exist(user):
    assert user.get_active_group() is None


def test_user__set_active_group(user):
    group = AuthGroup.objects.first()
    user.set_active_group(group)
    assert set(user.groups.all()) == {group}


def test_user__get_active_group__sets_instance_cache(user):
    group = AuthGroup.objects.first()
    user.groups.set([group])
    assert user.get_active_group() == group
    assert user._active_group == group


def test_user__get_active_group__uses_instance_cache(user):
    group = AuthGroup.objects.first()
    user._active_group = group
    assert user.get_active_group() == group


def test_user__set_active_group__sets_instance_cache(user):
    group = AuthGroup.objects.last()
    user.set_active_group(group)
    assert user._active_group == group


def test_user__has_multiple_groups__yes(user):
    user.available_groups.set(AuthGroup.objects.all())
    assert user.has_multiple_groups()


def test_user__has_multiple_groups__no(user):
    group = AuthGroup.objects.first()
    user.available_groups.set([group])
    assert not user.has_multiple_groups()


def test_user__get_active_group_config(user):
    group = AuthGroup.objects.last()
    user.groups.set([group])
    assert user.get_active_group_config() == AUTH_GROUPS[group.name]


def test_user__save_related_person(person_factory):
    sso_id = faker.uuid4()
    person = person_factory(keycloak_id=sso_id)
    user = User.objects.create(sso_id=sso_id)
    assert user.person == person


def test_user__missing_related_person(caplog):
    user = User.objects.create(sso_id=faker.uuid4())
    assert user.person is None
    if not caplog.records:
        pytest.fail("Missing expected logging message.")
    for record in caplog.records:
        assert record.levelname == "WARNING"
        assert record.message == f"Missing Person with Keycloak ID: {user.sso_id}"


@pytest.mark.parametrize(
    "group_name, teams, expected",
    [
        (GROUP_NAME_PKS, ["pks_a"], ["ks_a"]),
        (GROUP_NAME_PKS, ["pks_a", "pms_b"], ["ks_a"]),
        (GROUP_NAME_PKS, ["pks_a", "pks_b"], ["ks_a", "ks_b"]),
        (GROUP_NAME_PMS, ["pms_b"], ["ks_b"]),
        (GROUP_NAME_PMS, ["pks_a", "pms_b"], ["ks_b"]),
        (GROUP_NAME_PMS, ["pms_a", "pms_b"], ["ks_a", "ks_b"]),
    ],
)
def test_user__get_active_regions(
    group_name, teams, expected, team_membership_factory, teams_extra, user
):
    for team in teams:
        team_membership_factory(
            person=user.person, team=teams_extra[team], role=TeamMembership.Role.HEAD
        )
    team_membership_factory(
        person=user.person,
        team=teams_extra["team_ks_b"],
        role=TeamMembership.Role.MEMBER,
    )
    group = AuthGroup.objects.get(name=group_name)
    user.set_active_group(group)
    assert set(user.get_active_regions()) == {teams_extra[t] for t in expected}


@pytest.mark.parametrize(
    "group_name, teams, expected",
    [
        (GROUP_NAME_PMS, ["pms_b"], ["ms_b"]),
        (GROUP_NAME_PMS, ["pks_a", "pms_b"], ["ms_b"]),
        (GROUP_NAME_PMS, ["pms_a", "pms_b"], ["ms_a", "ms_b"]),
    ],
)
def test_user__get_active_districts(
    group_name, teams, expected, team_membership_factory, teams_extra, user
):
    for team in teams:
        team_membership_factory(
            person=user.person, team=teams_extra[team], role=TeamMembership.Role.HEAD
        )
    team_membership_factory(
        person=user.person,
        team=teams_extra["team_ks_b"],
        role=TeamMembership.Role.MEMBER,
    )
    group = AuthGroup.objects.get(name=group_name)
    user.set_active_group(group)
    assert set(user.get_active_districts()) == {teams_extra[t] for t in expected}
