import pytest
from django.contrib.auth.models import Group as AuthGroup
from faker import Faker

from organization.models import Team, TeamMembership

from ..utils import reset_user_auth_groups

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture
def team_to(team_factory, teams_set):
    return team_factory(
        type=Team.Type.DEPARTMENT, shortcut_part="TO", parent=teams_set["cen"]
    )


@pytest.fixture
def team_rv(team_factory):
    return team_factory(type=Team.Type.RV, shortcut_part="RV")


@pytest.fixture
def user_nda(user_factory):
    return user_factory(person__has_nda=True)


def test_reset_user_auth_groups__mising_person(user_factory, caplog, mocker):
    user = user_factory(person=None)
    caplog.clear()
    reset_user_auth_groups(user, mocker.Mock())
    if not caplog.records:
        pytest.fail("Missing expected logging message.")
    for record in caplog.records:
        assert record.levelname == "WARNING"
        msg = f"User without related Person tried to login. SSO ID: {user.sso_id}"
        assert record.message == msg


def test_reset_user_auth_groups__mising_person__clears_staff_flag(user_factory):
    user = user_factory(person=None, is_staff=True)
    reset_user_auth_groups(user)
    user.refresh_from_db(fields=["is_staff"])
    assert not user.is_staff


def test_reset_user_auth_groups__no_available_groups(user_nda):
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 0


def test_reset_user_auth_groups__no_available_groups__cleans_staff_flag(user_factory):
    user = user_factory(is_staff=True, person__has_nda=True)
    reset_user_auth_groups(user)
    user.refresh_from_db(fields=["is_staff"])
    assert not user.is_staff


def test_reset_user_auth_groups__sets_staff_flag(
    user_nda, team_to, team_membership_factory
):
    team_membership_factory(
        person=user_nda.person, team=team_to, role=TeamMembership.Role.HEAD
    )
    reset_user_auth_groups(user_nda)
    user_nda.refresh_from_db(fields=["is_staff"])
    assert user_nda.is_staff


def test_reset_user_auth_groups__has_bound_group(
    user_nda, team_to, team_membership_factory
):
    team_membership_factory(
        person=user_nda.person, team=team_to, role=TeamMembership.Role.HEAD
    )
    user_nda.available_groups.clear()
    user_nda.groups.clear()
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 1
    assert user_nda.available_groups.filter(name="Admin TO").exists()
    assert user_nda.groups.count() == 1
    assert user_nda.groups.filter(name="Admin TO").exists()


def test_reset_user_auth_groups__has_bound_group__missing_nda(
    user, team_to, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=team_to, role=TeamMembership.Role.HEAD
    )
    user.available_groups.clear()
    user.groups.clear()
    reset_user_auth_groups(user)
    assert user.available_groups.count() == 0
    assert user.groups.count() == 0


def test_reset_user_auth_groups__has_multiple_bound_groups(
    user_nda, team_to, team_rv, team_membership_factory
):
    team_membership_factory(
        person=user_nda.person, team=team_to, role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user_nda.person, team=team_rv, role=TeamMembership.Role.CF_REPRESENTATIVE
    )
    user_nda.available_groups.clear()
    user_nda.groups.clear()
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 2
    assert user_nda.available_groups.filter(name="Admin TO").exists()
    assert user_nda.available_groups.filter(name="Člen RV").exists()
    assert user_nda.groups.count() == 1
    assert user_nda.groups.filter(name="Admin TO").exists()


def test_reset_user_auth_groups__has_multiple_bound_groups__missing_nda(
    user, team_to, team_rv, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=team_to, role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user.person, team=team_rv, role=TeamMembership.Role.CF_REPRESENTATIVE
    )
    user.available_groups.clear()
    user.groups.clear()
    reset_user_auth_groups(user)
    assert user.available_groups.count() == 1
    assert user.available_groups.filter(name="Člen RV").exists()
    assert user.groups.count() == 1
    assert user.groups.filter(name="Člen RV").exists()


def test_reset_user_auth_groups__ignore_past_membership(
    user_nda, team_to, team_rv, team_membership_factory
):
    team_membership_factory(
        person=user_nda.person, team=team_to, role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user_nda.person,
        team=team_rv,
        role=TeamMembership.Role.CF_REPRESENTATIVE,
        ended_at=fake.past_date(),
    )
    user_nda.available_groups.clear()
    user_nda.groups.clear()
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 1
    assert user_nda.available_groups.filter(name="Admin TO").exists()
    assert user_nda.groups.count() == 1
    assert user_nda.groups.filter(name="Admin TO").exists()


def test_reset_user_auth_groups__sets_available_groups_and_active_group(
    user_nda, team_to, team_membership_factory
):
    team_membership_factory(
        person=user_nda.person, team=team_to, role=TeamMembership.Role.HEAD
    )
    user_nda.available_groups.set(AuthGroup.objects.all())
    user_nda.set_active_group(AuthGroup.objects.get(name="Člen PMS"))
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 1
    assert user_nda.available_groups.filter(name="Admin TO").exists()
    assert user_nda.groups.count() == 1
    assert user_nda.groups.filter(name="Admin TO").exists()


def test_reset_user_auth_groups__keep_active_group_if_available(
    user_nda, team_to, team_rv, team_membership_factory
):
    team_membership_factory(
        person=user_nda.person, team=team_to, role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user_nda.person, team=team_rv, role=TeamMembership.Role.CF_REPRESENTATIVE
    )
    user_nda.available_groups.set(AuthGroup.objects.filter(name="Člen RV"))
    user_nda.set_active_group(AuthGroup.objects.get(name="Člen RV"))
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 2
    assert user_nda.available_groups.filter(name="Admin TO").exists()
    assert user_nda.available_groups.filter(name="Člen RV").exists()
    assert user_nda.groups.count() == 1
    assert user_nda.groups.filter(name="Člen RV").exists()


def test_reset_user_auth_groups__clean_if_no_avaliable_groups(user_nda):
    user_nda.available_groups.set(AuthGroup.objects.all())
    user_nda.groups.set(AuthGroup.objects.filter(name="Člen PMS"))
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 0
    assert user_nda.groups.count() == 0


def test_reset_user_auth_groups__condition_mismatch(
    user_nda, team_factory, team_membership_factory
):
    # vytvoříme tým TO s `shortcut`
    team_factory(type=Team.Type.DEPARTMENT, shortcut="TO")
    # vytvoříme tým bez `shortcut`
    team = team_factory(type=Team.Type.TEAM, shortcut=None)
    team_membership_factory(
        person=user_nda.person, team=team, role=TeamMembership.Role.HEAD
    )
    # tohle by mělo padnout na `ValueError` kvůli mixu podmínek pro `type` a `shortcut`:
    #  - MembershipCondition(role='head', type='team', shortcut=None)
    #  - MembershipCondition(role='head', type=None, shortcut='TO')
    # ale je to ošetřeno, tak by to padnout nemělo!
    try:
        reset_user_auth_groups(user_nda)
    except ValueError:
        pytest.fail()
    assert user_nda.available_groups.count() == 0
    assert user_nda.groups.count() == 0
