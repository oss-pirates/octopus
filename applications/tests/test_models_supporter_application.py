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

from ..models import SupporterApplication


@pytest.fixture
def approver(user_factory):
    return user_factory()


@pytest.fixture
def new_application(supporter_application):
    return supporter_application


@pytest.fixture
def cancelled_application(supporter_application, user):
    supporter_application.cancel(user)
    return supporter_application


@pytest.fixture
def approved_application(supporter_application, user):
    supporter_application.approve(user)
    return supporter_application


@pytest.fixture
def inactive_application(supporter_application, user):
    supporter_application.deactivate(user)
    return supporter_application


@pytest.fixture
def rejected_application(supporter_application, user):
    supporter_application.reject(user, None)
    return supporter_application


def test_create_incorrectly(person):
    with pytest.raises(RuntimeError):
        SupporterApplication.objects.create(person=person)


def test_create(person_wht, user):
    application = SupporterApplication.create(person_wht, user)
    assert application.status == SupporterApplication.Status.NEW
    assert application.person == person_wht
    assert application.team == person_wht.home_team
    assert application.created_by == user
    assert PersonEvent.objects.filter(
        person=person_wht,
        set_by=user,
        date=application.created_at.date(),
        event=PersonEvent.Event.SUPPORTER_APPLIED,
        note="KS T – MS T",
        is_auto=False,
    ).exists()


def test_create__with_note(person_wht, user):
    SupporterApplication.create(person_wht, user, note="best in tests")
    assert PersonEvent.objects.filter(
        person=person_wht, note="KS T – MS T | best in tests"
    ).exists()


def test_create__has_new_application(person_wht, user):
    SupporterApplication.create(person_wht, user)
    with pytest.raises(ValueError) as excinfo:
        SupporterApplication.create(person_wht, user)
    assert str(excinfo.value) == "Žádost stát se RegP pro danou osobu již existuje."


def test_create__has_inactive_application(person_wht, user):
    application = SupporterApplication.create(person_wht, user)
    application.status = SupporterApplication.Status.INACTIVE
    application.save()
    with pytest.raises(ValueError) as excinfo:
        SupporterApplication.create(person_wht, user)
    assert str(excinfo.value) == "Žádost stát se RegP pro danou osobu již existuje."


@pytest.mark.parametrize(
    "old_status",
    [
        SupporterApplication.Status.APPROVED,
        SupporterApplication.Status.CANCELLED,
        SupporterApplication.Status.REJECTED,
    ],
)
def test_create__has_old_application(person_wht, user, old_status):
    application = SupporterApplication.create(person_wht, user)
    application.status = old_status
    application.save()
    try:
        SupporterApplication.create(person_wht, user)
    except:
        pytest.fail()


@pytest.mark.parametrize(
    "person_status",
    [
        Person.Status.SUPPORTER,
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_SUPPORTER,
        Person.Status.SUSPENDED_MEMBER,
        Person.Status.DEAD,
    ],
)
def test_create__wrong_person_status(person_factory, user, teams_set, person_status):
    person = person_factory(status=person_status)
    with pytest.raises(ValueError) as excinfo:
        SupporterApplication.create(person, teams_set["ks_a"], user)
    assert (
        str(excinfo.value)
        == "Žádost stát se RegP je omezena pouze na osoby se statusem 'osoba'."
    )


@pytest.mark.parametrize(
    "application_fixture", ["new_application", "inactive_application"]
)
def test_cancel(application_fixture, user, request):
    application = request.getfixturevalue(application_fixture)
    application.cancel(user)
    application.refresh_from_db(fields=["status"])
    assert application.status == SupporterApplication.Status.CANCELLED


@pytest.mark.parametrize(
    "application_fixture",
    ["cancelled_application", "approved_application", "rejected_application"],
)
def test_cancel__wrong_status(application_fixture, user, request):
    application = request.getfixturevalue(application_fixture)
    with pytest.raises(ValueError):
        application.cancel(user)


def test_approve(new_application, user, approver):
    new_application.approve(approver)
    new_application.refresh_from_db()
    assert new_application.status == SupporterApplication.Status.APPROVED
    assert new_application.created_by == user
    assert new_application.approved_by == approver
    assert PersonEvent.objects.filter(
        person=new_application.person,
        set_by=approver,
        date=new_application.changed_at.date(),
        event=PersonEvent.Event.SUPPORTER_ACCEPTED,
        note=None,
        is_auto=False,
    ).exists()


@pytest.mark.parametrize(
    "application_fixture",
    [
        "inactive_application",
        "approved_application",
        "cancelled_application",
        "rejected_application",
    ],
)
def test_approve__wrong_status(application_fixture, approver, request):
    application = request.getfixturevalue(application_fixture)
    with pytest.raises(ValueError):
        application.approve(approver)


def test_reject(new_application, user, approver):
    new_application.reject(approver, "reason")
    new_application.refresh_from_db()
    assert new_application.status == SupporterApplication.Status.REJECTED
    assert new_application.created_by == user
    assert new_application.approved_by == approver
    assert new_application.rejection_reason == "reason"
    assert PersonEvent.objects.filter(
        person=new_application.person,
        set_by=approver,
        date=new_application.changed_at.date(),
        event=PersonEvent.Event.SUPPORTER_REJECTED,
        note=None,
        is_auto=False,
    ).exists()


@pytest.mark.parametrize(
    "application_fixture",
    [
        "inactive_application",
        "approved_application",
        "cancelled_application",
        "rejected_application",
    ],
)
def test_reject__wrong_status(application_fixture, approver, request):
    application = request.getfixturevalue(application_fixture)
    with pytest.raises(ValueError):
        application.reject(approver, None)


def test_can_process__no_permission(supporter_application, approver):
    assert supporter_application.can_process(approver) is False


def test_can_process__ao_admin(supporter_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_ADMIN_AO))
    assert supporter_application.can_process(approver) is True


def test_can_process__to_admin(supporter_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_ADMIN_TO))
    assert supporter_application.can_process(approver) is False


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
    supporter_application_factory,
    approver,
    team_membership_factory,
    teams_set,
    person_factory,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_set[team_key].parent)
    team_membership_factory(
        person=person, team=teams_set[team_key], role=TeamMembership.Role.MEMBER
    )
    supporter_application = supporter_application_factory(person=person)
    team_membership_factory(
        person=approver.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_PKS))
    assert supporter_application.can_process(approver) is expected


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
    supporter_application_factory,
    approver,
    team_membership_factory,
    teams_set,
    person_factory,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_set[team_key].parent)
    team_membership_factory(
        person=person, team=teams_set[team_key], role=TeamMembership.Role.MEMBER
    )
    supporter_application = supporter_application_factory(person=person)
    team_membership_factory(
        person=approver.person, team=teams_set["pms_a"], role=TeamMembership.Role.HEAD
    )
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_PMS))
    assert supporter_application.can_process(approver) is expected


def test_can_deactivate__no_permission(supporter_application, approver):
    assert supporter_application.can_deactivate(approver) is False


def test_can_deactivate__ao_admin(supporter_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_ADMIN_AO))
    assert supporter_application.can_deactivate(approver) is True


def test_can_deactivate__to_admin(supporter_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_ADMIN_TO))
    assert supporter_application.can_deactivate(approver) is False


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
    supporter_application_factory,
    approver,
    team_membership_factory,
    teams_set,
    person_factory,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_set[team_key].parent)
    team_membership_factory(
        person=person, team=teams_set[team_key], role=TeamMembership.Role.MEMBER
    )
    supporter_application = supporter_application_factory(person=person)
    team_membership_factory(
        person=approver.person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_PKS))
    assert supporter_application.can_deactivate(approver) is expected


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
    supporter_application_factory,
    approver,
    team_membership_factory,
    teams_set,
    person_factory,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_set[team_key].parent)
    team_membership_factory(
        person=person, team=teams_set[team_key], role=TeamMembership.Role.MEMBER
    )
    supporter_application = supporter_application_factory(person=person)
    team_membership_factory(
        person=approver.person, team=teams_set["pms_a"], role=TeamMembership.Role.HEAD
    )
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_PMS))
    assert supporter_application.can_deactivate(approver) is expected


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
    supporter_application_factory,
    approver,
    team_membership_factory,
    teams_extra,
    person_factory,
    team_key,
    expected,
):
    person = person_factory(home_team=teams_extra[team_key].parent)
    team_membership_factory(
        person=person, team=teams_extra[team_key], role=TeamMembership.Role.MEMBER
    )
    supporter_application = supporter_application_factory(person=person)
    team_membership_factory(
        person=approver.person,
        team=teams_extra["koks_a"],
        role=TeamMembership.Role.MEMBER,
    )
    approver.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_KOKS))
    assert supporter_application.can_deactivate(approver) is expected


def test_deactivate(new_application, user):
    new_application.deactivate(user)
    new_application.refresh_from_db(fields=["status"])
    assert new_application.status == SupporterApplication.Status.INACTIVE


@pytest.mark.parametrize(
    "application_fixture",
    [
        "inactive_application",
        "approved_application",
        "cancelled_application",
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
    assert inactive_application.status == SupporterApplication.Status.NEW


@pytest.mark.parametrize(
    "application_fixture",
    [
        "new_application",
        "approved_application",
        "cancelled_application",
        "rejected_application",
    ],
)
def test_reactivate__wrong_status(application_fixture, user, request):
    application = request.getfixturevalue(application_fixture)
    with pytest.raises(ValueError):
        application.reactivate(user)
