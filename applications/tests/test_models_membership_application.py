import pytest
from django.contrib.auth.models import Group as AuthGroup

pytestmark = pytest.mark.django_db

from organization.models import TeamMembership
from people.models import Person, PersonEvent
from users.config import (
    GROUP_NAME_ADMIN_AO,
    GROUP_NAME_ADMIN_TO,
    GROUP_NAME_KOKS,
    GROUP_NAME_PKS,
    GROUP_NAME_PMS,
)

from ..models import MembershipApplication, SupporterApplication


@pytest.fixture
def approver(user_factory):
    return user_factory()


@pytest.fixture
def confirmer(user_factory):
    return user_factory()


@pytest.fixture
def new_application(membership_application):
    return membership_application


@pytest.fixture
def cancelled_application(membership_application, user):
    membership_application.cancel(user)
    return membership_application


@pytest.fixture
def approved_application(membership_application, user):
    membership_application.approve(user, None)
    return membership_application


@pytest.fixture
def confirmed_application(approved_application, confirmer):
    approved_application.confirm(confirmer)
    return approved_application


@pytest.fixture
def inactive_application(membership_application, user):
    membership_application.deactivate(user)
    return membership_application


@pytest.fixture
def rejected_application(membership_application, user):
    membership_application.reject(user, None, None)
    return membership_application


def test_create_incorrectly(person):
    with pytest.raises(RuntimeError):
        MembershipApplication.objects.create(person=person)


def test_create(person_wht, user):
    application = MembershipApplication.create(person_wht, user)
    assert application.status == MembershipApplication.Status.NEW
    assert application.person == person_wht
    assert application.team == person_wht.home_team
    assert application.created_by == user
    assert PersonEvent.objects.filter(
        person=person_wht,
        set_by=user,
        date=application.created_at.date(),
        event=PersonEvent.Event.MEMBERSHIP_APPLIED,
        note="KS T – MS T",
        is_auto=False,
    ).exists()


def test_create__with_note(person_wht, user):
    MembershipApplication.create(person_wht, user, note="testing it")
    assert PersonEvent.objects.filter(
        person=person_wht, note="KS T – MS T | testing it"
    ).exists()


@pytest.mark.parametrize(
    "old_status",
    [
        MembershipApplication.Status.NEW,
        MembershipApplication.Status.INACTIVE,
        MembershipApplication.Status.APPROVED,
    ],
)
def test_create__has_new_application(person_wht, user, old_status):
    application = MembershipApplication.create(person_wht, user)
    application.status = old_status
    application.save()
    with pytest.raises(ValueError) as excinfo:
        MembershipApplication.create(person_wht, user)
    assert str(excinfo.value) == "Žádost stát se členem pro danou osobu již existuje."


@pytest.mark.parametrize(
    "old_status",
    [
        MembershipApplication.Status.DONE,
        MembershipApplication.Status.CANCELLED,
        MembershipApplication.Status.REJECTED,
    ],
)
def test_create__has_old_application(person_wht, user, old_status):
    application = MembershipApplication.create(person_wht, user)
    application.status = old_status
    application.save()
    try:
        MembershipApplication.create(person_wht, user)
    except:
        pytest.fail()


@pytest.mark.parametrize(
    "person_status",
    [
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_SUPPORTER,
        Person.Status.SUSPENDED_MEMBER,
        Person.Status.DEAD,
    ],
)
def test_create__wrong_person_status(person_factory, user, person_status):
    person = person_factory(status=person_status)
    with pytest.raises(ValueError) as excinfo:
        MembershipApplication.create(person, user)
    assert (
        str(excinfo.value)
        == "Žádost stát se členem je omezena pouze na osoby se statusem 'osoba' nebo 'RegP'."
    )


@pytest.mark.parametrize(
    "application_fixture", ["new_application", "inactive_application"]
)
def test_cancel(application_fixture, user, request):
    application = request.getfixturevalue(application_fixture)
    application.cancel(user)
    application.refresh_from_db(fields=["status"])
    assert application.status == MembershipApplication.Status.CANCELLED


@pytest.mark.parametrize(
    "application_fixture",
    [
        "cancelled_application",
        "approved_application",
        "confirmed_application",
        "rejected_application",
    ],
)
def test_cancel__wrong_status(application_fixture, user, request):
    application = request.getfixturevalue(application_fixture)
    with pytest.raises(ValueError):
        application.cancel(user)


def test_approve(membership_application, user, approver):
    membership_application.approve(approver, "https://foo.bar")
    membership_application.refresh_from_db()
    assert membership_application.status == MembershipApplication.Status.APPROVED
    assert membership_application.created_by == user
    assert membership_application.is_approved is True
    assert membership_application.approved_by == approver
    assert membership_application.acceptation_url == "https://foo.bar"
    assert PersonEvent.objects.filter(
        person=membership_application.person,
        set_by=approver,
        date=membership_application.changed_at.date(),
        event=PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        note="https://foo.bar",
        is_auto=False,
    ).exists()


@pytest.mark.parametrize(
    "application_fixture",
    [
        "inactive_application",
        "approved_application",
        "cancelled_application",
        "confirmed_application",
        "rejected_application",
    ],
)
def test_approve__wrong_status(application_fixture, approver, request):
    application = request.getfixturevalue(application_fixture)
    with pytest.raises(ValueError):
        application.approve(approver, None)


def test_reject(membership_application, user, approver):
    membership_application.reject(approver, "https://foo.bar", "reason")
    membership_application.refresh_from_db()
    assert membership_application.status == MembershipApplication.Status.REJECTED
    assert membership_application.created_by == user
    assert membership_application.is_approved is False
    assert membership_application.approved_by == approver
    assert membership_application.acceptation_url == "https://foo.bar"
    assert membership_application.rejection_reason == "reason"
    assert PersonEvent.objects.filter(
        person=membership_application.person,
        set_by=approver,
        date=membership_application.changed_at.date(),
        event=PersonEvent.Event.MEMBERSHIP_REJECTED,
        note="https://foo.bar",
        is_auto=False,
    ).exists()


@pytest.mark.parametrize(
    "application_fixture",
    [
        "inactive_application",
        "approved_application",
        "cancelled_application",
        "confirmed_application",
        "rejected_application",
    ],
)
def test_reject__wrong_status(application_fixture, approver, request):
    application = request.getfixturevalue(application_fixture)
    with pytest.raises(ValueError):
        application.reject(approver, None, None)


def test_confirm(membership_application, user, approver, confirmer):
    membership_application.approve(approver, None)
    membership_application.confirm(confirmer)
    membership_application.refresh_from_db()
    assert membership_application.status == MembershipApplication.Status.DONE
    assert membership_application.created_by == user
    assert membership_application.is_approved is True
    assert membership_application.approved_by == approver
    assert membership_application.is_confirmed is True
    assert membership_application.confirmed_by == confirmer
    assert PersonEvent.objects.filter(
        person=membership_application.person,
        set_by=confirmer,
        date=membership_application.changed_at.date(),
        event=PersonEvent.Event.MEMBERSHIP_APPLICATION,
        note=None,
        is_auto=False,
    ).exists()


@pytest.mark.parametrize(
    "application_fixture",
    [
        "new_application",
        "inactive_application",
        "cancelled_application",
        "confirmed_application",
        "rejected_application",
    ],
)
def test_confirm__wrong_status(application_fixture, confirmer, request):
    application = request.getfixturevalue(application_fixture)
    with pytest.raises(ValueError):
        application.confirm(confirmer)


def test_can_process__no_permission(membership_application, approver):
    assert membership_application.can_process(approver) is False


def test_can_process__ao_admin(membership_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_ADMIN_AO))
    assert membership_application.can_process(approver) is True


def test_can_process__to_admin(membership_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_ADMIN_TO))
    assert membership_application.can_process(approver) is False


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("kf_a", True),
        ("kf_b", False),
        ("mf_a", False),
        ("mf_b", False),
    ],
)
def test_can_process__pks(
    membership_application_factory,
    approver,
    team_membership_factory,
    person_factory,
    teams_set,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_set[team_key].parent)
    team_membership_factory(
        person=person, team=teams_set[team_key], role=TeamMembership.Role.MEMBER
    )
    membership_application = membership_application_factory(person=person)
    team_membership_factory(
        person=approver.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_PKS))
    assert membership_application.can_process(approver) is expected


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("kf_a", False),
        ("kf_b", False),
        ("mf_a", True),
        ("mf_b", False),
    ],
)
def test_can_process__pms(
    membership_application_factory,
    approver,
    team_membership_factory,
    person_factory,
    teams_set,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_set[team_key].parent)
    team_membership_factory(
        person=person, team=teams_set[team_key], role=TeamMembership.Role.MEMBER
    )
    membership_application = membership_application_factory(person=person)
    team_membership_factory(
        person=approver.person, team=teams_set["pms_a"], role=TeamMembership.Role.HEAD
    )
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_PMS))
    assert membership_application.can_process(approver) is expected


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("kf_a", True),
        ("kf_b", False),
        ("mf_a", True),
        ("mf_b", False),
    ],
)
def test_can_process__koks(
    membership_application_factory,
    approver,
    team_membership_factory,
    person_factory,
    teams_extra,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_extra[team_key].parent)
    team_membership_factory(
        person=person, team=teams_extra[team_key], role=TeamMembership.Role.MEMBER
    )
    membership_application = membership_application_factory(person=person)
    team_membership_factory(
        person=approver.person,
        team=teams_extra["koks_a"],
        role=TeamMembership.Role.MEMBER,
    )
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_KOKS))
    assert membership_application.can_process(approver) is expected


def test_can_deactivate__no_permission(membership_application, approver):
    assert membership_application.can_deactivate(approver) is False


def test_can_deactivate__ao_admin(membership_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_ADMIN_AO))
    assert membership_application.can_deactivate(approver) is True


def test_can_deactivate__to_admin(membership_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_ADMIN_TO))
    assert membership_application.can_deactivate(approver) is False


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("kf_a", True),
        ("kf_b", False),
        ("mf_a", False),
        ("mf_b", False),
    ],
)
def test_can_deactivate__pks(
    membership_application_factory,
    approver,
    team_membership_factory,
    person_factory,
    teams_set,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_set[team_key].parent)
    team_membership_factory(
        person=person, team=teams_set[team_key], role=TeamMembership.Role.MEMBER
    )
    membership_application = membership_application_factory(person=person)
    team_membership_factory(
        person=approver.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_PKS))
    assert membership_application.can_deactivate(approver) is expected


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("kf_a", False),
        ("kf_b", False),
        ("mf_a", True),
        ("mf_b", False),
    ],
)
def test_can_deactivate__pms(
    membership_application_factory,
    approver,
    team_membership_factory,
    person_factory,
    teams_set,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_set[team_key].parent)
    team_membership_factory(
        person=person, team=teams_set[team_key], role=TeamMembership.Role.MEMBER
    )
    membership_application = membership_application_factory(person=person)
    team_membership_factory(
        person=approver.person, team=teams_set["pms_a"], role=TeamMembership.Role.HEAD
    )
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_PMS))
    assert membership_application.can_deactivate(approver) is expected


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("kf_a", True),
        ("kf_b", False),
        ("mf_a", True),
        ("mf_b", False),
    ],
)
def test_can_deactivate__koks(
    membership_application_factory,
    approver,
    team_membership_factory,
    person_factory,
    teams_extra,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_extra[team_key].parent)
    team_membership_factory(
        person=person, team=teams_extra[team_key], role=TeamMembership.Role.MEMBER
    )
    membership_application = membership_application_factory(person=person)
    team_membership_factory(
        person=approver.person,
        team=teams_extra["koks_a"],
        role=TeamMembership.Role.MEMBER,
    )
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_KOKS))
    assert membership_application.can_deactivate(approver) is expected


def test_approve__cancels_new_supporter_applications(
    membership_application_factory,
    supporter_application_factory,
    person_factory,
    approver,
    teams_set,
):
    person = person_factory(home_team=teams_set["ks_a"])
    supporter_application = supporter_application_factory(person=person)
    membership_application = membership_application_factory(person=person)
    membership_application.approve(approver, "https://foo.bar")
    membership_application.refresh_from_db()
    supporter_application.refresh_from_db()
    assert membership_application.status == MembershipApplication.Status.APPROVED
    assert supporter_application.status == SupporterApplication.Status.CANCELLED


def test_deactivate(new_application, user):
    new_application.deactivate(user)
    new_application.refresh_from_db(fields=["status"])
    assert new_application.status == MembershipApplication.Status.INACTIVE


@pytest.mark.parametrize(
    "application_fixture",
    [
        "inactive_application",
        "approved_application",
        "cancelled_application",
        "confirmed_application",
        "rejected_application",
    ],
)
def test_deactivate__wrong_status(application_fixture, user, request):
    application = request.getfixturevalue(application_fixture)
    with pytest.raises(ValueError):
        application.deactivate(user)


def test_reactivate(inactive_application, user):
    inactive_application.reactivate(user)
    inactive_application.refresh_from_db(fields=["status"])
    assert inactive_application.status == MembershipApplication.Status.NEW


@pytest.mark.parametrize(
    "application_fixture",
    [
        "new_application",
        "approved_application",
        "cancelled_application",
        "confirmed_application",
        "rejected_application",
    ],
)
def test_reactivate__wrong_status(application_fixture, user, request):
    application = request.getfixturevalue(application_fixture)
    with pytest.raises(ValueError):
        application.reactivate(user)
