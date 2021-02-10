import pytest
from django.contrib.auth.models import Group

pytestmark = pytest.mark.django_db

from organization.models import TeamMembership
from people.models import PersonEvent

from ..models import Verification


@pytest.fixture
def approver(user_factory):
    return user_factory()


def test_verification__create_incorrectly(person):
    with pytest.raises(RuntimeError):
        Verification.objects.create(person=person)


def test_verification__create(person, user):
    verification = Verification.create(person, user)
    assert verification.status == Verification.NEW
    assert verification.person == person
    assert verification.created_by == user
    assert PersonEvent.objects.filter(
        person=person,
        set_by=user,
        date=verification.created_at.date(),
        event=PersonEvent.VERIFICATION_APPLIED,
        note=None,
        is_auto=False,
    ).exists()


def test_verification__create__with_note(person, user):
    Verification.create(person, user, note="just a test")
    assert PersonEvent.objects.filter(person=person, note="just a test").exists()


def test_verification__create__cancels_previous(person, user):
    old = Verification.create(person, user)
    Verification.create(person, user)
    old.refresh_from_db(fields=["status"])
    assert old.status == Verification.CANCELLED


def test_verification__approve(person, user_factory):
    creator = user_factory()
    approver = user_factory()
    verification = Verification.create(person, creator)
    verification.approve(approver)
    verification.refresh_from_db()
    assert verification.status == Verification.APPROVED
    assert verification.created_by == creator
    assert verification.approved_by == approver
    assert PersonEvent.objects.filter(
        person=person,
        set_by=approver,
        date=verification.changed_at.date(),
        event=PersonEvent.VERIFICATION_DONE,
        note=None,
        is_auto=False,
    ).exists()


def test_verification__approve__already_approved(person, user_factory):
    creator = user_factory()
    approver = user_factory()
    verification = Verification.create(person, creator)
    verification.approve(approver)
    verification.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        verification.approve(approver)


def test_verification__approve__already_cancelled(person, user_factory):
    creator = user_factory()
    approver = user_factory()
    verification = Verification.create(person, creator)
    verification.cancel(creator)
    verification.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        verification.approve(approver)


def test_verification__approve__no_self_approvals(person, user_factory):
    user = user_factory(person=person)
    verification = Verification.create(person, user)
    with pytest.raises(ValueError):
        verification.approve(user)


def test_verification__cancel(person, user):
    verification = Verification.create(person, user)
    verification.cancel(user)
    verification.refresh_from_db(fields=["status"])
    assert verification.status == Verification.CANCELLED


def test_verification__cancel__already_approved(person, user_factory):
    creator = user_factory()
    approver = user_factory()
    verification = Verification.create(person, creator)
    verification.approve(approver)
    verification.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        verification.cancel(creator)


def test_verification__cancel__already_cancelled(person, user):
    verification = Verification.create(person, user)
    verification.cancel(user)
    verification.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        verification.cancel(user)


def test_verification__can_process__no_permisson(verification, approver):
    assert verification.can_process(approver) is False


def test_verification__can_process__ao_admin(verification, approver):
    approver.set_active_group(Group.objects.get(name="Správce AO"))
    assert verification.can_process(approver) is True


def test_verification__can_process__to_admin(verification, approver):
    approver.set_active_group(Group.objects.get(name="Admin TO"))
    assert verification.can_process(approver) is False


@pytest.mark.parametrize(
    "person_team, expected",
    [
        ("kf_a", True),
        ("kf_b", False),
        ("mf_a", True),
        ("mf_b", False),
    ],
)
def test_verification__can_process__region_by_pks(
    verification, approver, teams_set, team_membership_factory, person_team, expected
):
    approver.set_active_group(Group.objects.get(name="Člen PKS"))
    team_membership_factory(
        person=approver.person, team=teams_set["pks_a"], role=TeamMembership.HEAD
    )
    team_membership_factory(person=verification.person, team=teams_set[person_team])
    assert verification.can_process(approver) is expected


@pytest.mark.parametrize(
    "person_team, expected",
    [
        ("kf_a", True),
        ("kf_b", False),
        ("mf_a", True),
        ("mf_b", False),
    ],
)
def test_verification__can_process__region_by_pms(
    verification, approver, teams_set, team_membership_factory, person_team, expected
):
    approver.set_active_group(Group.objects.get(name="Člen PMS"))
    team_membership_factory(
        person=approver.person, team=teams_set["pms_a"], role=TeamMembership.HEAD
    )
    team_membership_factory(person=verification.person, team=teams_set[person_team])
    assert verification.can_process(approver) is expected
