from datetime import datetime

import pytest

from ..management.commands.send_applications_summary import (
    weekly_registrations_count,
    weekly_registrations_without_applications_count,
)

pytestmark = pytest.mark.django_db


@pytest.mark.freeze_time("2024-01-30")
def test_weekly_registrations_count(registration_factory, teams_set):
    registration_factory(person__home_team=teams_set["ks_a"], is_finished=True)
    registration_factory(person__home_team=teams_set["ks_a"], is_finished=True)
    # different KS
    registration_factory(person__home_team=teams_set["ks_b"], is_finished=True)
    # not finished
    registration_factory(person__home_team=teams_set["ks_a"], is_finished=False)
    # old
    r = registration_factory(person__home_team=teams_set["ks_a"], is_finished=True)
    r.created_at = datetime(2024, 1, 10)
    r.save()
    # deactivated person
    registration_factory(
        person__home_team=teams_set["ks_a"], person__is_active=False, is_finished=True
    )
    assert weekly_registrations_count(teams_set["ks_a"]) == 2


@pytest.mark.freeze_time("2024-01-30")
def test_weekly_registrations_without_applications_count(
    registration_factory,
    verification_application_factory,
    supporter_application_factory,
    membership_application_factory,
    teams_set,
):
    registration_factory(person__home_team=teams_set["ks_a"], is_finished=True)
    registration_factory(person__home_team=teams_set["ks_a"], is_finished=True)
    # different KS
    registration_factory(person__home_team=teams_set["ks_b"], is_finished=True)
    # not finished
    registration_factory(person__home_team=teams_set["ks_a"], is_finished=False)
    # old
    r = registration_factory(person__home_team=teams_set["ks_a"], is_finished=True)
    r.created_at = datetime(2024, 1, 10)
    r.save()
    # deactivated person
    registration_factory(
        person__home_team=teams_set["ks_a"], person__is_active=False, is_finished=True
    )
    # has verification application
    r1 = registration_factory(person__home_team=teams_set["ks_a"], is_finished=True)
    verification_application_factory(person=r1.person)
    # has supporter application
    r2 = registration_factory(person__home_team=teams_set["ks_a"], is_finished=True)
    supporter_application_factory(person=r2.person)
    # has membership application
    r3 = registration_factory(person__home_team=teams_set["ks_a"], is_finished=True)
    membership_application_factory(person=r3.person)
    # has all applications
    r4 = registration_factory(person__home_team=teams_set["ks_a"], is_finished=True)
    verification_application_factory(person=r4.person)
    supporter_application_factory(person=r4.person)
    membership_application_factory(person=r4.person)
    assert weekly_registrations_without_applications_count(teams_set["ks_a"]) == 2
    assert weekly_registrations_count(teams_set["ks_a"]) == 6
