"""
Tests of model organization.GroupMembership
"""

import pytest

from ..models import GroupMembership, GroupMembershipLog

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def automock_group_membership_log_add():
    pass


@pytest.fixture(autouse=True)
def automock_group_membership_log_remove():
    pass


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


def test_save__update_email_alias_targets(person, group, mocker):
    m_update = mocker.patch.object(group, "update_email_alias_targets")
    GroupMembership.objects.create(person=person, group=group)
    m_update.assert_called_once()


def test_save__update_email_alias_targets__not_on_update(person, group, mocker):
    m_update = mocker.patch.object(group, "update_email_alias_targets")
    gm = GroupMembership.objects.create(person=person, group=group)
    m_update.reset_mock()
    gm.save()
    m_update.assert_not_called()


def test_delete__update_email_alias_targets(person, group, mocker):
    m_update = mocker.patch.object(group, "update_email_alias_targets")
    gm = GroupMembership.objects.create(person=person, group=group)
    m_update.reset_mock()
    gm.delete()
    m_update.assert_called_once()
