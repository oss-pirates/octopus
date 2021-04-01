import pytest
from django.contrib.auth.models import Group

pytestmark = pytest.mark.django_db

from organization.models import TeamMembership
from people.models import Person, PersonEvent

from ..models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)


@pytest.fixture
def approver(user_factory):
    return user_factory()


def test_verification_application__create_incorrectly(person):
    with pytest.raises(RuntimeError):
        VerificationApplication.objects.create(person=person)


def test_verification_application__create(person, user):
    verification_application = VerificationApplication.create(person, user)
    assert verification_application.status == VerificationApplication.NEW
    assert verification_application.person == person
    assert verification_application.created_by == user
    assert PersonEvent.objects.filter(
        person=person,
        set_by=user,
        date=verification_application.created_at.date(),
        event=PersonEvent.VERIFICATION_APPLIED,
        note=None,
        is_auto=False,
    ).exists()


def test_verification_application__create__with_note(person, user):
    VerificationApplication.create(person, user, note="just a test")
    assert PersonEvent.objects.filter(person=person, note="just a test").exists()


def test_verification_application__create__cancels_previous(person, user):
    old = VerificationApplication.create(person, user)
    VerificationApplication.create(person, user)
    old.refresh_from_db(fields=["status"])
    assert old.status == VerificationApplication.CANCELLED


def test_verification_application__approve(
    verification_application, user, person, approver
):
    verification_application.approve(approver)
    verification_application.refresh_from_db()
    assert verification_application.status == VerificationApplication.APPROVED
    assert verification_application.created_by == user
    assert verification_application.approved_by == approver
    assert PersonEvent.objects.filter(
        person=person,
        set_by=approver,
        date=verification_application.changed_at.date(),
        event=PersonEvent.VERIFICATION_DONE,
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
    verification_application, user
):
    with pytest.raises(ValueError):
        verification_application.approve(user)


def test_verification_application__cancel(verification_application, user):
    verification_application.cancel(user)
    verification_application.refresh_from_db(fields=["status"])
    assert verification_application.status == VerificationApplication.CANCELLED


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
    approver.set_active_group(Group.objects.get(name="Správce AO"))
    assert verification_application.can_process(approver) is True


def test_verification_application__can_process__to_admin(
    verification_application, approver
):
    approver.set_active_group(Group.objects.get(name="Admin TO"))
    assert verification_application.can_process(approver) is False


@pytest.mark.parametrize(
    "person_team, expected",
    [
        ("kf_a", True),
        ("kf_b", False),
        ("mf_a", True),
        ("mf_b", False),
    ],
)
def test_verification_application__can_process__region_by_pks(
    verification_application,
    approver,
    teams_set,
    team_membership_factory,
    person_team,
    expected,
):
    approver.set_active_group(Group.objects.get(name="Člen PKS"))
    team_membership_factory(
        person=approver.person, team=teams_set["pks_a"], role=TeamMembership.HEAD
    )
    team_membership_factory(
        person=verification_application.person, team=teams_set[person_team]
    )
    assert verification_application.can_process(approver) is expected


@pytest.mark.parametrize(
    "person_team, expected",
    [
        ("kf_a", True),
        ("kf_b", False),
        ("mf_a", True),
        ("mf_b", False),
    ],
)
def test_verification_application__can_process__region_by_pms(
    verification_application,
    approver,
    teams_set,
    team_membership_factory,
    person_team,
    expected,
):
    approver.set_active_group(Group.objects.get(name="Člen PMS"))
    team_membership_factory(
        person=approver.person, team=teams_set["pms_a"], role=TeamMembership.HEAD
    )
    team_membership_factory(
        person=verification_application.person, team=teams_set[person_team]
    )
    assert verification_application.can_process(approver) is expected


def test_supporter_application__create_incorrectly(person):
    with pytest.raises(RuntimeError):
        SupporterApplication.objects.create(person=person)


def test_supporter_application__create(person, teams_set, user):
    application = SupporterApplication.create(person, teams_set["ks_a"], user)
    assert application.status == SupporterApplication.NEW
    assert application.person == person
    assert application.team == teams_set["ks_a"]
    assert application.created_by == user
    assert PersonEvent.objects.filter(
        person=person,
        set_by=user,
        date=application.created_at.date(),
        event=PersonEvent.SUPPORTER_APPLIED,
        note=None,
        is_auto=False,
    ).exists()


def test_supporter_application__create__with_note(person, teams_set, user):
    SupporterApplication.create(person, teams_set["ks_a"], user, note="best in tests")
    assert PersonEvent.objects.filter(person=person, note="best in tests").exists()


@pytest.mark.parametrize("team_key", ["ks_a", "ms_b"])
def test_supporter_application__create__allowed_team_type(
    person, teams_set, user, team_key
):
    try:
        SupporterApplication.create(person, teams_set[team_key], user)
    except:
        pytest.fail()


# namátkový test pár možností
@pytest.mark.parametrize("team_key", ["kf_a", "mf_b", "cf", "pks_b"])
def test_supporter_application__create__wrong_team_type(
    person, teams_set, user, team_key
):
    with pytest.raises(ValueError):
        SupporterApplication.create(person, teams_set[team_key], user)


def test_supporter_application__create__has_new_application(person, teams_set, user):
    SupporterApplication.create(person, teams_set["ks_a"], user)
    with pytest.raises(ValueError) as excinfo:
        SupporterApplication.create(person, teams_set["ks_a"], user)
    assert str(excinfo.value) == "Žádost stát se RegP pro danou osobu již existuje."


@pytest.mark.parametrize(
    "old_status", [SupporterApplication.APPROVED, SupporterApplication.CANCELLED]
)
def test_supporter_application__create__has_old_application(
    person, teams_set, user, old_status
):
    application = SupporterApplication.create(person, teams_set["ks_a"], user)
    application.status = old_status
    application.save()
    try:
        SupporterApplication.create(person, teams_set["ks_a"], user)
    except:
        pytest.fail()


@pytest.mark.parametrize(
    "person_status",
    [
        Person.SUPPORTER,
        Person.MEMBER,
        Person.SUSPENDED_SUPPORTER,
        Person.SUSPENDED_MEMBER,
        Person.DEAD,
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


def test_supporter_application__cancel(supporter_application, user):
    supporter_application.cancel(user)
    supporter_application.refresh_from_db(fields=["status"])
    assert supporter_application.status == SupporterApplication.CANCELLED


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


def test_supporter_application__approve(supporter_application, person, user, approver):
    supporter_application.approve(approver)
    supporter_application.refresh_from_db()
    assert supporter_application.status == SupporterApplication.APPROVED
    assert supporter_application.created_by == user
    assert supporter_application.approved_by == approver
    assert PersonEvent.objects.filter(
        person=person,
        set_by=approver,
        date=supporter_application.changed_at.date(),
        event=PersonEvent.SUPPORTER_ACCEPTED,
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
    approver.set_active_group(Group.objects.get(name="Správce AO"))
    assert supporter_application.can_process(approver) is True


def test_supporter_application__can_process__to_admin(supporter_application, approver):
    approver.set_active_group(Group.objects.get(name="Admin TO"))
    assert supporter_application.can_process(approver) is False


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("ks_a", True),
        ("ks_b", False),
        ("ms_a", False),
        ("ms_b", False),
    ],
)
def test_supporter_application__can_process__pks(
    supporter_application_factory,
    approver,
    team_membership_factory,
    teams_set,
    team_key,
    expected,
):
    approver.set_active_group(Group.objects.get(name="Člen PKS"))
    team_membership_factory(
        person=approver.person, team=teams_set["pks_a"], role=TeamMembership.HEAD
    )
    supporter_application = supporter_application_factory(team=teams_set[team_key])
    assert supporter_application.can_process(approver) is expected


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("ks_a", False),
        ("ks_b", False),
        ("ms_a", True),
        ("ms_b", False),
    ],
)
def test_supporter_application__can_process__pms(
    supporter_application_factory,
    approver,
    team_membership_factory,
    teams_set,
    team_key,
    expected,
):
    approver.set_active_group(Group.objects.get(name="Člen PMS"))
    team_membership_factory(
        person=approver.person, team=teams_set["pms_a"], role=TeamMembership.HEAD
    )
    supporter_application = supporter_application_factory(team=teams_set[team_key])
    assert supporter_application.can_process(approver) is expected


def test_membership_application__create_incorrectly(person):
    with pytest.raises(RuntimeError):
        MembershipApplication.objects.create(person=person)


def test_membership_application__create(person, teams_set, user):
    application = MembershipApplication.create(person, teams_set["ks_a"], user)
    assert application.status == MembershipApplication.NEW
    assert application.person == person
    assert application.team == teams_set["ks_a"]
    assert application.created_by == user
    assert PersonEvent.objects.filter(
        person=person,
        set_by=user,
        date=application.created_at.date(),
        event=PersonEvent.MEMBERSHIP_APPLIED,
        note=None,
        is_auto=False,
    ).exists()


def test_membership_application__create__with_note(person, teams_set, user):
    MembershipApplication.create(person, teams_set["ks_a"], user, note="testing it")
    assert PersonEvent.objects.filter(person=person, note="testing it").exists()


@pytest.mark.parametrize("team_key", ["ks_a", "ms_b"])
def test_membership_application__create__allowed_team_type(
    person, teams_set, user, team_key
):
    try:
        MembershipApplication.create(person, teams_set[team_key], user)
    except:
        pytest.fail()


# namátkový test pár možností
@pytest.mark.parametrize("team_key", ["kf_a", "mf_b", "cf", "pks_b"])
def test_membership_application__create__wrong_team_type(
    person, teams_set, user, team_key
):
    with pytest.raises(ValueError):
        MembershipApplication.create(person, teams_set[team_key], user)


def test_membership_application__create__has_new_application(person, teams_set, user):
    MembershipApplication.create(person, teams_set["ks_a"], user)
    with pytest.raises(ValueError) as excinfo:
        MembershipApplication.create(person, teams_set["ks_a"], user)
    assert str(excinfo.value) == "Žádost stát se členem pro danou osobu již existuje."


@pytest.mark.parametrize(
    "old_status", [MembershipApplication.APPROVED, MembershipApplication.CANCELLED]
)
def test_membership_application__create__has_old_application(
    person, teams_set, user, old_status
):
    application = MembershipApplication.create(person, teams_set["ks_a"], user)
    application.status = old_status
    application.save()
    try:
        MembershipApplication.create(person, teams_set["ks_a"], user)
    except:
        pytest.fail()


@pytest.mark.parametrize(
    "person_status",
    [
        Person.MEMBER,
        Person.SUSPENDED_SUPPORTER,
        Person.SUSPENDED_MEMBER,
        Person.DEAD,
    ],
)
def test_membership_application__create__wrong_person_status(
    person_factory, user, teams_set, person_status
):
    person = person_factory(status=person_status)
    with pytest.raises(ValueError) as excinfo:
        MembershipApplication.create(person, teams_set["ks_a"], user)
    assert (
        str(excinfo.value)
        == "Žádost stát se členem je omezena pouze na osoby se statusem 'osoba' nebo 'RegP'."
    )


def test_membership_application__cancel(membership_application, user):
    membership_application.cancel(user)
    membership_application.refresh_from_db(fields=["status"])
    assert membership_application.status == MembershipApplication.CANCELLED


def test_membership_application__cancel__already_approved(
    membership_application, user, approver
):
    membership_application.approve(approver, None)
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


def test_membership_application__approve(
    membership_application, person, user, approver
):
    membership_application.approve(approver, "https://foo.bar")
    membership_application.refresh_from_db()
    assert membership_application.status == MembershipApplication.APPROVED
    assert membership_application.created_by == user
    assert membership_application.approved_by == approver
    assert membership_application.acceptation_url == "https://foo.bar"
    assert PersonEvent.objects.filter(
        person=person,
        set_by=approver,
        date=membership_application.changed_at.date(),
        event=PersonEvent.MEMBERSHIP_ACCEPTED,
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


def test_membership_application__approve__already_cancelled(
    membership_application, approver, user
):
    membership_application.cancel(user)
    membership_application.refresh_from_db(fields=["status"])
    with pytest.raises(ValueError):
        membership_application.approve(approver, None)


def test_membership_application__can_process__no_permission(
    membership_application, approver
):
    assert membership_application.can_process(approver) is False


def test_membership_application__can_process__ao_admin(
    membership_application, approver
):
    approver.set_active_group(Group.objects.get(name="Správce AO"))
    assert membership_application.can_process(approver) is True


def test_membership_application__can_process__to_admin(
    membership_application, approver
):
    approver.set_active_group(Group.objects.get(name="Admin TO"))
    assert membership_application.can_process(approver) is False


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("ks_a", True),
        ("ks_b", False),
        ("ms_a", False),
        ("ms_b", False),
    ],
)
def test_membership_application__can_process__pks(
    membership_application_factory,
    approver,
    team_membership_factory,
    teams_set,
    team_key,
    expected,
):
    approver.set_active_group(Group.objects.get(name="Člen PKS"))
    team_membership_factory(
        person=approver.person, team=teams_set["pks_a"], role=TeamMembership.HEAD
    )
    membership_application = membership_application_factory(team=teams_set[team_key])
    assert membership_application.can_process(approver) is expected


@pytest.mark.parametrize(
    "team_key, expected",
    [
        ("ks_a", False),
        ("ks_b", False),
        ("ms_a", True),
        ("ms_b", False),
    ],
)
def test_membership_application__can_process__pms(
    membership_application_factory,
    approver,
    team_membership_factory,
    teams_set,
    team_key,
    expected,
):
    approver.set_active_group(Group.objects.get(name="Člen PMS"))
    team_membership_factory(
        person=approver.person, team=teams_set["pms_a"], role=TeamMembership.HEAD
    )
    membership_application = membership_application_factory(team=teams_set[team_key])
    assert membership_application.can_process(approver) is expected
