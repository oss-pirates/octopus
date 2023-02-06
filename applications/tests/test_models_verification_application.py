import pytest
from django.contrib.auth.models import Group as AuthGroup

pytestmark = pytest.mark.django_db

from organization.models import TeamMembership
from people.models import PersonEvent

from ..models import VerificationApplication


@pytest.fixture(autouse=True)
def person_events_side_effects_mock(mocker):
    mocker.patch("people.models.person_event.process_team_membership")
    mocker.patch("people.models.person_event.send_person_event_notifications")


@pytest.fixture
def approver(user_factory):
    return user_factory()


def test_create_incorrectly(person_wht):
    with pytest.raises(RuntimeError):
        VerificationApplication.objects.create(person=person_wht)


def test_create(person_wht, user):
    verification_application = VerificationApplication.create(person_wht, user)
    assert verification_application.status == VerificationApplication.Status.NEW
    assert verification_application.person == person_wht
    assert verification_application.team == person_wht.home_team
    assert verification_application.created_by == user
    assert PersonEvent.objects.filter(
        person=person_wht,
        set_by=user,
        date=verification_application.created_at.date(),
        event=PersonEvent.Event.VERIFICATION_APPLIED,
        note="KS T – MS T",
        is_auto=False,
    ).exists()


def test_create__with_note(person_wht, user):
    VerificationApplication.create(person_wht, user, note="just a test")
    assert PersonEvent.objects.filter(
        person=person_wht, note="KS T – MS T | just a test"
    ).exists()


def test_create__has_new_application(person_wht, user):
    VerificationApplication.create(person_wht, user)
    with pytest.raises(ValueError) as excinfo:
        VerificationApplication.create(person_wht, user)
    assert (
        str(excinfo.value) == "Žádost ověření totožnosti pro danou osobu již existuje."
    )


def test_create__has_inactive_application(person_wht, user):
    application = VerificationApplication.create(person_wht, user)
    application.status = VerificationApplication.Status.INACTIVE
    application.save()
    with pytest.raises(ValueError) as excinfo:
        VerificationApplication.create(person_wht, user)
    assert (
        str(excinfo.value) == "Žádost ověření totožnosti pro danou osobu již existuje."
    )


@pytest.mark.parametrize(
    "old_status",
    [VerificationApplication.Status.APPROVED, VerificationApplication.Status.CANCELLED],
)
def test_create__has_old_application(person_wht, user, old_status):
    application = VerificationApplication.create(person_wht, user)
    application.status = old_status
    application.save()
    try:
        VerificationApplication.create(person_wht, user)
    except:
        pytest.fail()


def test_approve(verification_application, user, approver):
    verification_application.approve(approver)
    verification_application.refresh_from_db()
    assert verification_application.status == VerificationApplication.Status.APPROVED
    assert verification_application.created_by == user
    assert verification_application.approved_by == approver
    assert PersonEvent.objects.filter(
        person=verification_application.person,
        set_by=approver,
        date=verification_application.changed_at.date(),
        event=PersonEvent.Event.VERIFICATION_DONE,
        note=None,
        is_auto=False,
    ).exists()


def test_approve__already_approved(verification_application, approver):
    verification_application.approve(approver)
    verification_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        verification_application.approve(approver)


def test_approve__already_cancelled(verification_application, user, approver):
    verification_application.cancel(user)
    verification_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        verification_application.approve(approver)


def test_approve__no_self_approvals(verification_application, user_factory):
    user = user_factory(person=verification_application.person)
    with pytest.raises(ValueError):
        verification_application.approve(user)


def test_cancel__new(verification_application, user):
    verification_application.cancel(user)
    verification_application.refresh_from_db(fields=["status"])
    assert verification_application.status == VerificationApplication.Status.CANCELLED


def test_cancel__inactive(verification_application, user):
    verification_application.status = VerificationApplication.Status.INACTIVE
    verification_application.save()
    verification_application.cancel(user)
    verification_application.refresh_from_db(fields=["status"])
    assert verification_application.status == VerificationApplication.Status.CANCELLED


def test_cancel__already_approved(verification_application, approver, user):
    verification_application.approve(approver)
    verification_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        verification_application.cancel(user)


def test_cancel__already_cancelled(verification_application, user):
    verification_application.cancel(user)
    verification_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        verification_application.cancel(user)


def test_can_process__no_permisson(verification_application, approver):
    assert verification_application.can_process(approver) is False


def test_can_process__ao_admin(verification_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name="Správce AO"))
    assert verification_application.can_process(approver) is True


def test_can_process__to_admin(verification_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name="Admin TO"))
    assert verification_application.can_process(approver) is False


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("kf_a", True),
        ("kf_b", False),
        ("mf_a", True),
        ("mf_b", False),
    ],
)
def test_can_process__region_by_pks(
    verification_application_factory,
    approver,
    teams_set,
    team_membership_factory,
    person_factory,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_set[team_key].parent)
    team_membership_factory(
        person=person, team=teams_set[team_key], role=TeamMembership.Role.MEMBER
    )
    verification_application = verification_application_factory(person=person)
    team_membership_factory(
        person=approver.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    approver.set_active_group(AuthGroup.objects.get(name="Člen PKS"))
    assert verification_application.can_process(approver) is expected


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("kf_a", True),
        ("kf_b", False),
        ("mf_a", True),
        ("mf_b", False),
    ],
)
def test_can_process__region_by_pms(
    verification_application_factory,
    approver,
    teams_set,
    team_membership_factory,
    person_factory,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_set[team_key].parent)
    team_membership_factory(
        person=person, team=teams_set[team_key], role=TeamMembership.Role.MEMBER
    )
    verification_application = verification_application_factory(person=person)
    team_membership_factory(
        person=approver.person, team=teams_set["pms_a"], role=TeamMembership.Role.HEAD
    )
    approver.set_active_group(AuthGroup.objects.get(name="Člen PMS"))
    assert verification_application.can_process(approver) is expected


def test_can_deactivate__no_permisson(verification_application, approver):
    assert verification_application.can_deactivate(approver) is False


def test_can_deactivate__ao_admin(verification_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name="Správce AO"))
    assert verification_application.can_deactivate(approver) is True


def test_can_deactivate__to_admin(verification_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name="Admin TO"))
    assert verification_application.can_deactivate(approver) is False


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("kf_a", True),
        ("kf_b", False),
        ("mf_a", True),
        ("mf_b", False),
    ],
)
def test_can_deactivate__region_by_pks(
    verification_application_factory,
    approver,
    teams_set,
    team_membership_factory,
    person_factory,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_set[team_key].parent)
    team_membership_factory(
        person=person, team=teams_set[team_key], role=TeamMembership.Role.MEMBER
    )
    verification_application = verification_application_factory(person=person)
    team_membership_factory(
        person=approver.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    approver.set_active_group(AuthGroup.objects.get(name="Člen PKS"))
    assert verification_application.can_deactivate(approver) is expected


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("kf_a", True),
        ("kf_b", False),
        ("mf_a", True),
        ("mf_b", False),
    ],
)
def test_can_deactivate__region_by_pms(
    verification_application_factory,
    approver,
    teams_set,
    team_membership_factory,
    person_factory,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_set[team_key].parent)
    team_membership_factory(
        person=person, team=teams_set[team_key], role=TeamMembership.Role.MEMBER
    )
    verification_application = verification_application_factory(person=person)
    team_membership_factory(
        person=approver.person, team=teams_set["pms_a"], role=TeamMembership.Role.HEAD
    )
    approver.set_active_group(AuthGroup.objects.get(name="Člen PMS"))
    assert verification_application.can_deactivate(approver) is expected


def test_get_active__new(verification_application):
    assert (
        VerificationApplication.get_active(verification_application.person)
        == verification_application
    )


def test_get_active__inactive(verification_application):
    verification_application.status = VerificationApplication.Status.INACTIVE
    verification_application.save()
    assert (
        VerificationApplication.get_active(verification_application.person)
        == verification_application
    )


def test_get_active__approved(verification_application, approver):
    verification_application.approve(approver)
    assert VerificationApplication.get_active(verification_application.person) is None


def test_get_active__cancelled(verification_application, user):
    verification_application.cancel(user)
    assert VerificationApplication.get_active(verification_application.person) is None


def test_get_active__does_not_exist(person):
    assert VerificationApplication.get_active(person) is None
