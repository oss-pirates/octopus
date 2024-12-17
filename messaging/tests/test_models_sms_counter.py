"""
Tests of model messsaging.SmsCounter
"""

import pytest
from django.contrib.auth.models import Group as AuthGroup

from organization.models import TeamMembership
from users.config import GROUP_NAME_ADMIN_AO, GROUP_NAME_PKS

from ..models import SmsCounter

pytestmark = pytest.mark.django_db


def test_get_avaliable_counters__limit_by_region(
    team_membership_factory, teams_set, user, sms_counter_factory
):
    sc1 = sms_counter_factory(team=teams_set["ks_a"])
    sms_counter_factory(team=teams_set["party"])
    team_membership_factory(
        person=user.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    group = AuthGroup.objects.get(name=GROUP_NAME_PKS)
    user.set_active_group(group)
    assert set(SmsCounter.get_avaliable_counters(user)) == {sc1}


def test_get_avaliable_counters__unlimited(
    team_membership_factory, teams_set, user, sms_counter_factory
):
    sc1 = sms_counter_factory(team=teams_set["ks_a"])
    sc2 = sms_counter_factory(team=teams_set["party"])
    sc3 = sms_counter_factory(team=teams_set["ks_b"])
    team_membership_factory(
        person=user.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    group = AuthGroup.objects.get(name=GROUP_NAME_ADMIN_AO)
    user.set_active_group(group)
    assert set(SmsCounter.get_avaliable_counters(user)) == {sc1, sc2, sc3}
