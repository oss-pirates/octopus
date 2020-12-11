import pytest
from django.contrib.auth.models import Group

from organization.models import Team, TeamMembership

from ..signals import set_user_groups

pytestmark = pytest.mark.django_db


@pytest.fixture
def team_to(team_factory):
    return team_factory(type=Team.DEPARTMENT, shortcut="TO")


@pytest.fixture
def team_pks(team_factory):
    return team_factory(type=Team.PKS, shortcut="PKS OLK")


def test_set_user_groups__mising_person(user, caplog):
    set_user_groups(None, user, False, {"sub": user.sso_id})
    if not caplog.records:
        pytest.fail("Missing expected logging message.")
    for record in caplog.records:
        assert record.levelname == "WARNING"
        assert record.message == f"Missing Person with Keycloak ID '{user.sso_id}'."


def test_set_user_groups__mising_person__clears_staff_flag(user_factory):
    user = user_factory(is_staff=True)
    set_user_groups(None, user, False, {"sub": user.sso_id})
    user.refresh_from_db(fields=["is_staff"])
    assert not user.is_staff


def test_set_user_groups__no_available_groups(user, person_factory):
    person_factory(keycloak_id=user.sso_id, has_nda=True)
    set_user_groups(None, user, False, {"sub": user.sso_id})
    assert user.available_groups.count() == 0


def test_set_user_groups__has_bound_group(
    user, person_factory, team_to, team_membership_factory
):
    person = person_factory(keycloak_id=user.sso_id, has_nda=True)
    team_membership_factory(person=person, team=team_to, role=TeamMembership.HEAD)
    set_user_groups(None, user, False, {"sub": user.sso_id})
    assert user.available_groups.count() == 1
    assert user.available_groups.filter(name="Vedoucí TO").exists()
    assert user.groups.count() == 1
    assert user.groups.filter(name="Vedoucí TO").exists()


def test_set_user_groups__has_multiple_bound_groups(
    user, person_factory, team_to, team_pks, team_membership_factory
):
    person = person_factory(keycloak_id=user.sso_id, has_nda=True)
    team_membership_factory(person=person, team=team_to, role=TeamMembership.HEAD)
    team_membership_factory(person=person, team=team_pks, role=TeamMembership.DEPUTY_3)
    set_user_groups(None, user, False, {"sub": user.sso_id})
    assert user.available_groups.count() == 2
    assert user.available_groups.filter(name="Vedoucí TO").exists()
    assert user.available_groups.filter(name="Člen PKS").exists()
    assert user.groups.count() == 1
    assert user.groups.filter(name="Vedoucí TO").exists()


def test_set_user_groups__sets_available_groups_and_active_group(
    user, person_factory, team_to, team_membership_factory
):
    person = person_factory(keycloak_id=user.sso_id, has_nda=True)
    team_membership_factory(person=person, team=team_to, role=TeamMembership.HEAD)
    user.available_groups.set(Group.objects.all())
    user.groups.set(Group.objects.filter(name="Člen PMS"))
    set_user_groups(None, user, False, {"sub": user.sso_id})
    assert user.available_groups.count() == 1
    assert user.available_groups.filter(name="Vedoucí TO").exists()
    assert user.groups.count() == 1
    assert user.groups.filter(name="Vedoucí TO").exists()


def test_set_user_groups__keep_active_group_if_available(
    user, person_factory, team_to, team_pks, team_membership_factory
):
    person = person_factory(keycloak_id=user.sso_id, has_nda=True)
    team_membership_factory(person=person, team=team_to, role=TeamMembership.HEAD)
    team_membership_factory(person=person, team=team_pks, role=TeamMembership.DEPUTY_3)
    user.available_groups.set(Group.objects.filter(name="Člen PKS"))
    user.groups.set(Group.objects.filter(name="Člen PKS"))
    set_user_groups(None, user, False, {"sub": user.sso_id})
    assert user.available_groups.count() == 2
    assert user.available_groups.filter(name="Vedoucí TO").exists()
    assert user.available_groups.filter(name="Člen PKS").exists()
    assert user.groups.count() == 1
    assert user.groups.filter(name="Člen PKS").exists()


def test_set_user_groups__clean_if_no_avaliable_groups(user, person_factory):
    person_factory(keycloak_id=user.sso_id, has_nda=True)
    user.available_groups.set(Group.objects.all())
    user.groups.set(Group.objects.filter(name="Člen PMS"))
    set_user_groups(None, user, False, {"sub": user.sso_id})
    assert user.available_groups.count() == 0
    assert user.groups.count() == 0


def test_set_user_groups__sets_staff_flag(
    user, person_factory, team_to, team_membership_factory
):
    person = person_factory(keycloak_id=user.sso_id, has_nda=True)
    team_membership_factory(person=person, team=team_to, role=TeamMembership.HEAD)
    set_user_groups(None, user, False, {"sub": user.sso_id})
    user.refresh_from_db(fields=["is_staff"])
    assert user.is_staff


def test_set_user_groups__cleans_staff_flag(user_factory, person_factory):
    user = user_factory(is_staff=True)
    person_factory(keycloak_id=user.sso_id, has_nda=True)
    set_user_groups(None, user, False, {"sub": user.sso_id})
    user.refresh_from_db(fields=["is_staff"])
    assert not user.is_staff


def test_set_user_groups__cleans_staff_flag__does_not_have_nda(
    user_factory, team_to, person_factory, team_membership_factory
):
    user = user_factory(is_staff=True)
    person = person_factory(keycloak_id=user.sso_id, has_nda=False)
    team_membership_factory(person=person, team=team_to, role=TeamMembership.HEAD)
    set_user_groups(None, user, False, {"sub": user.sso_id})
    user.refresh_from_db(fields=["is_staff"])
    assert not user.is_staff
