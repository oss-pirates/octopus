import pytest

pytestmark = pytest.mark.django_db

from people.models import PersonEvent

from ..models import Verification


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
