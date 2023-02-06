import pytest
from django.contrib.auth.models import Group as AuthGroup

pytestmark = pytest.mark.django_db

from organization.models import TeamMembership
from people.models import Person, PersonEvent

from ..models import SupporterApplication


@pytest.fixture(autouse=True)
def person_events_side_effects_mock(mocker):
    mocker.patch("people.models.person_event.process_team_membership")
    mocker.patch("people.models.person_event.send_person_event_notifications")


@pytest.fixture
def approver(user_factory):
    return user_factory()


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
    [SupporterApplication.Status.APPROVED, SupporterApplication.Status.CANCELLED],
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


def test_cancel__new(supporter_application, user):
    supporter_application.cancel(user)
    supporter_application.refresh_from_db(fields=["status"])
    assert supporter_application.status == SupporterApplication.Status.CANCELLED


def test_cancel__inactive(supporter_application, user):
    supporter_application.status = SupporterApplication.Status.INACTIVE
    supporter_application.save()
    supporter_application.cancel(user)
    supporter_application.refresh_from_db(fields=["status"])
    assert supporter_application.status == SupporterApplication.Status.CANCELLED


def test_cancel__already_approved(supporter_application, user, approver):
    supporter_application.approve(approver)
    supporter_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        supporter_application.cancel(user)


def test_cancel__already_cancelled(supporter_application, user):
    supporter_application.cancel(user)
    supporter_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        supporter_application.cancel(user)


def test_approve(supporter_application, user, approver):
    supporter_application.approve(approver)
    supporter_application.refresh_from_db()
    assert supporter_application.status == SupporterApplication.Status.APPROVED
    assert supporter_application.created_by == user
    assert supporter_application.approved_by == approver
    assert PersonEvent.objects.filter(
        person=supporter_application.person,
        set_by=approver,
        date=supporter_application.changed_at.date(),
        event=PersonEvent.Event.SUPPORTER_ACCEPTED,
        note=None,
        is_auto=False,
    ).exists()


def test_approve__already_approved(supporter_application, approver):
    supporter_application.approve(approver)
    supporter_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        supporter_application.approve(approver)


def test_approve__already_cancelled(supporter_application, approver, user):
    supporter_application.cancel(user)
    supporter_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        supporter_application.approve(approver)


def test_can_process__no_permission(supporter_application, approver):
    assert supporter_application.can_process(approver) is False


def test_can_process__ao_admin(supporter_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name="Správce AO"))
    assert supporter_application.can_process(approver) is True


def test_can_process__to_admin(supporter_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name="Admin TO"))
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
    approver.set_active_group(AuthGroup.objects.get(name="Člen PKS"))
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
    approver.set_active_group(AuthGroup.objects.get(name="Člen PMS"))
    assert supporter_application.can_process(approver) is expected


def test_can_deactivate__no_permission(supporter_application, approver):
    assert supporter_application.can_deactivate(approver) is False


def test_can_deactivate__ao_admin(supporter_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name="Správce AO"))
    assert supporter_application.can_deactivate(approver) is True


def test_can_deactivate__to_admin(supporter_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name="Admin TO"))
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
    approver.set_active_group(AuthGroup.objects.get(name="Člen PKS"))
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
    approver.set_active_group(AuthGroup.objects.get(name="Člen PMS"))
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
        person=approver.person,
        team=teams_set["koks_a"],
        role=TeamMembership.Role.MEMBER,
    )
    approver.set_active_group(AuthGroup.objects.get(name="KoKs"))
    assert supporter_application.can_deactivate(approver) is expected
