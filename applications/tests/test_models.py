import pytest
from django.contrib.auth.models import Group as AuthGroup

pytestmark = pytest.mark.django_db

from organization.models import TeamMembership
from people.models import Person, PersonEvent

from ..models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)


@pytest.fixture(autouse=True)
def person_events_side_effects_mock(mocker):
    mocker.patch("people.models.person_event.process_team_membership")
    mocker.patch("people.models.person_event.send_person_event_notifications")


@pytest.fixture
def approver(user_factory):
    return user_factory()


@pytest.fixture
def confirmer(user_factory):
    return user_factory()


def test_verification_application__create_incorrectly(person_wht):
    with pytest.raises(RuntimeError):
        VerificationApplication.objects.create(person=person_wht)


def test_verification_application__create(person_wht, user):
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


def test_verification_application__create__with_note(person_wht, user):
    VerificationApplication.create(person_wht, user, note="just a test")
    assert PersonEvent.objects.filter(
        person=person_wht, note="KS T – MS T | just a test"
    ).exists()


def test_verification_application__create__has_new_application(person_wht, user):
    VerificationApplication.create(person_wht, user)
    with pytest.raises(ValueError) as excinfo:
        VerificationApplication.create(person_wht, user)
    assert (
        str(excinfo.value) == "Žádost ověření totožnosti pro danou osobu již existuje."
    )


def test_verification_application__create__has_inactive_application(person_wht, user):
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
def test_verification_application__create__has_old_application(
    person_wht, user, old_status
):
    application = VerificationApplication.create(person_wht, user)
    application.status = old_status
    application.save()
    try:
        VerificationApplication.create(person_wht, user)
    except:
        pytest.fail()


def test_verification_application__approve(verification_application, user, approver):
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


def test_verification_application__approve__already_approved(
    verification_application, approver
):
    verification_application.approve(approver)
    verification_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        verification_application.approve(approver)


def test_verification_application__approve__already_cancelled(
    verification_application, user, approver
):
    verification_application.cancel(user)
    verification_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        verification_application.approve(approver)


def test_verification_application__approve__no_self_approvals(
    verification_application, user_factory
):
    user = user_factory(person=verification_application.person)
    with pytest.raises(ValueError):
        verification_application.approve(user)


def test_verification_application__cancel__new(verification_application, user):
    verification_application.cancel(user)
    verification_application.refresh_from_db(fields=["status"])
    assert verification_application.status == VerificationApplication.Status.CANCELLED


def test_verification_application__cancel__inactive(verification_application, user):
    verification_application.status = VerificationApplication.Status.INACTIVE
    verification_application.save()
    verification_application.cancel(user)
    verification_application.refresh_from_db(fields=["status"])
    assert verification_application.status == VerificationApplication.Status.CANCELLED


def test_verification_application__cancel__already_approved(
    verification_application, approver, user
):
    verification_application.approve(approver)
    verification_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        verification_application.cancel(user)


def test_verification_application__cancel__already_cancelled(
    verification_application, user
):
    verification_application.cancel(user)
    verification_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        verification_application.cancel(user)


def test_verification_application__can_process__no_permisson(
    verification_application, approver
):
    assert verification_application.can_process(approver) is False


def test_verification_application__can_process__ao_admin(
    verification_application, approver
):
    approver.set_active_group(AuthGroup.objects.get(name="Správce AO"))
    assert verification_application.can_process(approver) is True


def test_verification_application__can_process__to_admin(
    verification_application, approver
):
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
def test_verification_application__can_process__region_by_pks(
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
def test_verification_application__can_process__region_by_pms(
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


def test_verification_application__can_deactivate__no_permisson(
    verification_application, approver
):
    assert verification_application.can_deactivate(approver) is False


def test_verification_application__can_deactivate__ao_admin(
    verification_application, approver
):
    approver.set_active_group(AuthGroup.objects.get(name="Správce AO"))
    assert verification_application.can_deactivate(approver) is True


def test_verification_application__can_deactivate__to_admin(
    verification_application, approver
):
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
def test_verification_application__can_deactivate__region_by_pks(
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
def test_verification_application__can_deactivate__region_by_pms(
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


def test_verification_application__get_active__new(verification_application):
    assert (
        VerificationApplication.get_active(verification_application.person)
        == verification_application
    )


def test_verification_application__get_active__inactive(verification_application):
    verification_application.status = VerificationApplication.Status.INACTIVE
    verification_application.save()
    assert (
        VerificationApplication.get_active(verification_application.person)
        == verification_application
    )


def test_verification_application__get_active__approved(
    verification_application, approver
):
    verification_application.approve(approver)
    assert VerificationApplication.get_active(verification_application.person) is None


def test_verification_application__get_active__cancelled(
    verification_application, user
):
    verification_application.cancel(user)
    assert VerificationApplication.get_active(verification_application.person) is None


def test_verification_application__get_active__does_not_exist(person):
    assert VerificationApplication.get_active(person) is None


def test_supporter_application__create_incorrectly(person):
    with pytest.raises(RuntimeError):
        SupporterApplication.objects.create(person=person)


def test_supporter_application__create(person_wht, user):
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


def test_supporter_application__create__with_note(person_wht, user):
    SupporterApplication.create(person_wht, user, note="best in tests")
    assert PersonEvent.objects.filter(
        person=person_wht, note="KS T – MS T | best in tests"
    ).exists()


def test_supporter_application__create__has_new_application(person_wht, user):
    SupporterApplication.create(person_wht, user)
    with pytest.raises(ValueError) as excinfo:
        SupporterApplication.create(person_wht, user)
    assert str(excinfo.value) == "Žádost stát se RegP pro danou osobu již existuje."


def test_supporter_application__create__has_inactive_application(person_wht, user):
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
def test_supporter_application__create__has_old_application(
    person_wht, user, old_status
):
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
def test_supporter_application__create__wrong_person_status(
    person_factory, user, teams_set, person_status
):
    person = person_factory(status=person_status)
    with pytest.raises(ValueError) as excinfo:
        SupporterApplication.create(person, teams_set["ks_a"], user)
    assert (
        str(excinfo.value)
        == "Žádost stát se RegP je omezena pouze na osoby se statusem 'osoba'."
    )


def test_supporter_application__cancel__new(supporter_application, user):
    supporter_application.cancel(user)
    supporter_application.refresh_from_db(fields=["status"])
    assert supporter_application.status == SupporterApplication.Status.CANCELLED


def test_supporter_application__cancel__inactive(supporter_application, user):
    supporter_application.status = SupporterApplication.Status.INACTIVE
    supporter_application.save()
    supporter_application.cancel(user)
    supporter_application.refresh_from_db(fields=["status"])
    assert supporter_application.status == SupporterApplication.Status.CANCELLED


def test_supporter_application__cancel__already_approved(
    supporter_application, user, approver
):
    supporter_application.approve(approver)
    supporter_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        supporter_application.cancel(user)


def test_supporter_application__cancel__already_cancelled(supporter_application, user):
    supporter_application.cancel(user)
    supporter_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        supporter_application.cancel(user)


def test_supporter_application__approve(supporter_application, user, approver):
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


def test_supporter_application__approve__already_approved(
    supporter_application, approver
):
    supporter_application.approve(approver)
    supporter_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        supporter_application.approve(approver)


def test_supporter_application__approve__already_cancelled(
    supporter_application, approver, user
):
    supporter_application.cancel(user)
    supporter_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        supporter_application.approve(approver)


def test_supporter_application__can_process__no_permission(
    supporter_application, approver
):
    assert supporter_application.can_process(approver) is False


def test_supporter_application__can_process__ao_admin(supporter_application, approver):
    approver.set_active_group(AuthGroup.objects.get(name="Správce AO"))
    assert supporter_application.can_process(approver) is True


def test_supporter_application__can_process__to_admin(supporter_application, approver):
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
def test_supporter_application__can_process__pks(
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
def test_supporter_application__can_process__pms(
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


def test_supporter_application__can_deactivate__no_permission(
    supporter_application, approver
):
    assert supporter_application.can_deactivate(approver) is False


def test_supporter_application__can_deactivate__ao_admin(
    supporter_application, approver
):
    approver.set_active_group(AuthGroup.objects.get(name="Správce AO"))
    assert supporter_application.can_deactivate(approver) is True


def test_supporter_application__can_deactivate__to_admin(
    supporter_application, approver
):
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
def test_supporter_application__can_deactivate__pks(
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
def test_supporter_application__can_deactivate__pms(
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
def test_supporter_application__can_deactivate__koks(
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


def test_membership_application__create_incorrectly(person):
    with pytest.raises(RuntimeError):
        MembershipApplication.objects.create(person=person)


def test_membership_application__create(person_wht, user):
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


def test_membership_application__create__with_note(person_wht, user):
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
def test_membership_application__create__has_new_application(
    person_wht, user, old_status
):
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
    ],
)
def test_membership_application__create__has_old_application(
    person_wht, user, old_status
):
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
def test_membership_application__create__wrong_person_status(
    person_factory, user, person_status
):
    person = person_factory(status=person_status)
    with pytest.raises(ValueError) as excinfo:
        MembershipApplication.create(person, user)
    assert (
        str(excinfo.value)
        == "Žádost stát se členem je omezena pouze na osoby se statusem 'osoba' nebo 'RegP'."
    )


def test_membership_application__cancel__new(membership_application, user):
    membership_application.cancel(user)
    membership_application.refresh_from_db(fields=["status"])
    assert membership_application.status == MembershipApplication.Status.CANCELLED


def test_membership_application__cancel__inactive(membership_application, user):
    membership_application.status = MembershipApplication.Status.INACTIVE
    membership_application.save()
    membership_application.cancel(user)
    membership_application.refresh_from_db(fields=["status"])
    assert membership_application.status == MembershipApplication.Status.CANCELLED


def test_membership_application__cancel__already_approved(
    membership_application, user, approver
):
    membership_application.approve(approver, None)
    membership_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        membership_application.cancel(user)


def test_membership_application__cancel__already_done(
    membership_application, user, approver, confirmer
):
    membership_application.approve(approver, None)
    membership_application.confirm(confirmer)
    membership_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        membership_application.cancel(user)


def test_membership_application__cancel__already_cancelled(
    membership_application, user
):
    membership_application.cancel(user)
    membership_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        membership_application.cancel(user)


def test_membership_application__approve(membership_application, user, approver):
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


def test_membership_application__approve__already_approved(
    membership_application, approver
):
    membership_application.approve(approver, None)
    membership_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        membership_application.approve(approver, None)


def test_membership_application__approve__already_done(
    membership_application, approver, confirmer
):
    membership_application.approve(approver, None)
    membership_application.confirm(confirmer)
    membership_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        membership_application.approve(approver, None)


def test_membership_application__approve__already_cancelled(
    membership_application, approver, user
):
    membership_application.cancel(user)
    membership_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        membership_application.approve(approver, None)


def test_membership_application__confirm(
    membership_application, user, approver, confirmer
):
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


def test_membership_application__confirm__is_new(membership_application, confirmer):
    with pytest.raises(ValueError):
        membership_application.confirm(confirmer)


def test_membership_application__confirm__already_confirmed(
    membership_application, approver, confirmer
):
    membership_application.approve(approver, None)
    membership_application.confirm(confirmer)
    membership_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        membership_application.confirm(confirmer)


def test_membership_application__confirm__already_cancelled(
    membership_application, user, confirmer
):
    membership_application.cancel(user)
    membership_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        membership_application.confirm(confirmer)


def test_membership_application__can_process__no_permission(
    membership_application, approver
):
    assert membership_application.can_process(approver) is False


def test_membership_application__can_process__ao_admin(
    membership_application, approver
):
    approver.set_active_group(AuthGroup.objects.get(name="Správce AO"))
    assert membership_application.can_process(approver) is True


def test_membership_application__can_process__to_admin(
    membership_application, approver
):
    approver.set_active_group(AuthGroup.objects.get(name="Admin TO"))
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
def test_membership_application__can_process__pks(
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
    approver.set_active_group(AuthGroup.objects.get(name="Člen PKS"))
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
def test_membership_application__can_process__pms(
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
    approver.set_active_group(AuthGroup.objects.get(name="Člen PMS"))
    assert membership_application.can_process(approver) is expected


def test_membership_application__can_deactivate__no_permission(
    membership_application, approver
):
    assert membership_application.can_deactivate(approver) is False


def test_membership_application__can_deactivate__ao_admin(
    membership_application, approver
):
    approver.set_active_group(AuthGroup.objects.get(name="Správce AO"))
    assert membership_application.can_deactivate(approver) is True


def test_membership_application__can_deactivate__to_admin(
    membership_application, approver
):
    approver.set_active_group(AuthGroup.objects.get(name="Admin TO"))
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
def test_membership_application__can_deactivate__pks(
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
    approver.set_active_group(AuthGroup.objects.get(name="Člen PKS"))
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
def test_membership_application__can_deactivate__pms(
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
    approver.set_active_group(AuthGroup.objects.get(name="Člen PMS"))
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
def test_membership_application__can_deactivate__koks(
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
        person=approver.person,
        team=teams_set["koks_a"],
        role=TeamMembership.Role.MEMBER,
    )
    approver.set_active_group(AuthGroup.objects.get(name="KoKs"))
    assert membership_application.can_deactivate(approver) is expected


def test_membership_application__approve__cancels_new_supporter_applications(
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
