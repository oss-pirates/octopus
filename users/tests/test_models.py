import pytest
from django.contrib.auth.models import Group
from faker import Faker

from ..config import GROUPS
from ..models import User

pytestmark = pytest.mark.django_db

faker = Faker()


def test_user__get_active_group(user):
    group = Group.objects.first()
    user.groups.set([group])
    assert user.get_active_group() == group


def test_user__get_active_group__does_not_exist(user):
    assert user.get_active_group() is None


def test_user__set_active_group(user):
    group = Group.objects.first()
    user.set_active_group(group)
    assert set(user.groups.all()) == {group}


def test_user__get_active_group__sets_instance_cache(user):
    group = Group.objects.first()
    user.groups.set([group])
    assert user.get_active_group() == group
    assert user._active_group == group


def test_user__get_active_group__uses_instance_cache(user):
    group = Group.objects.first()
    user._active_group = group
    assert user.get_active_group() == group


def test_user__set_active_group__sets_instance_cache(user):
    group = Group.objects.last()
    user.set_active_group(group)
    assert user._active_group == group


def test_user__has_multiple_groups__yes(user):
    user.available_groups.set(Group.objects.all())
    assert user.has_multiple_groups()


def test_user__has_multiple_groups__no(user):
    group = Group.objects.first()
    user.available_groups.set([group])
    assert not user.has_multiple_groups()


def test_user__get_active_group_config(user):
    group = Group.objects.last()
    user.groups.set([group])
    assert user.get_active_group_config() == GROUPS[group.name]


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
