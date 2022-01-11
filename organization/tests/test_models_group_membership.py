"""
Tests of model organization.GroupMembership
"""

import pytest

from ..models import GroupMembership, GroupMembershipLog

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("auto", [True, False])
def test_save__log(person, group, auto):
    GroupMembership.objects.create(person=person, group=group, is_auto=auto)
    assert GroupMembershipLog.objects.filter(
        event=GroupMembershipLog.ADD, person=person, group=group, is_auto=auto
    ).exists()


@pytest.mark.parametrize("auto", [True, False])
def test_save__log__not_on_update(person, group, auto):
    gm = GroupMembership.objects.create(person=person, group=group, is_auto=auto)
    gm.save()
    assert (
        GroupMembershipLog.objects.filter(
            event=GroupMembershipLog.ADD, person=person, group=group, is_auto=auto
        ).count()
        == 1
    )


@pytest.mark.parametrize("auto", [True, False])
def test_delete__log(person, group, auto):
    gm = GroupMembership.objects.create(person=person, group=group, is_auto=auto)
    gm.delete()
    assert GroupMembershipLog.objects.filter(
        event=GroupMembershipLog.REMOVE, person=person, group=group, is_auto=auto
    ).exists()
