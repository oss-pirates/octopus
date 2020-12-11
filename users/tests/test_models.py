import pytest
from django.contrib.auth.models import Group

from ..config import GROUPS

pytestmark = pytest.mark.django_db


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
