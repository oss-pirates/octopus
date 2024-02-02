import pytest

from applications.models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)
from people.models import PersonEvent

from ..models import Team
from ..utils import create_default_district_teams, transfer_person

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def person_events_side_effects_mock(mocker):
    mocker.patch("people.models.person_event.process_email_account")
    mocker.patch("people.models.person_event.process_team_membership")
    mocker.patch("people.models.person_event.send_person_event_notifications")


def test_transfer_person(person_factory, teams_set, user):
    person = person_factory(home_team=teams_set["ms_a"])
    transfer_person(person, teams_set["ms_b"], user)
    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.home_team == teams_set["ms_b"]
    assert person.region == teams_set["ks_b"]
    assert person.district == teams_set["ms_b"]
    assert PersonEvent.objects.filter(
        person=person,
        event=PersonEvent.Event.TRANSFER,
        is_auto=False,
        set_by=user,
        note="KS A – MS A => KS B – MS B",
    ).exists()


def test_transfer_person__transfer_new_verification_application(
    person_factory, teams_set, verification_application_factory
):
    person = person_factory(home_team=teams_set["ms_a"])
    application = verification_application_factory(person=person)
    assert application.team == teams_set["ms_a"]
    transfer_person(person, teams_set["ms_b"])
    application.refresh_from_db(fields=["team"])
    assert application.team == teams_set["ms_b"]


def test_transfer_person__transfer_inactive_verification_application(
    person_factory, teams_set, verification_application_factory
):
    person = person_factory(home_team=teams_set["ms_a"])
    application = verification_application_factory(person=person)
    application.status = VerificationApplication.Status.INACTIVE
    application.save()
    assert application.team == teams_set["ms_a"]
    transfer_person(person, teams_set["ms_b"])
    application.refresh_from_db(fields=["team"])
    assert application.team == teams_set["ms_b"]


def test_transfer_person__keep_cancelled_verification_application(
    person_factory, teams_set, verification_application_factory, user
):
    person = person_factory(home_team=teams_set["ms_a"])
    application = verification_application_factory(person=person)
    application.cancel(user)
    assert application.team == teams_set["ms_a"]
    transfer_person(person, teams_set["ms_b"])
    application.refresh_from_db(fields=["team"])
    assert application.team == teams_set["ms_a"]


def test_transfer_person__keep_approved_verification_application(
    person_factory, teams_set, verification_application_factory, user
):
    person = person_factory(home_team=teams_set["ms_a"])
    application = verification_application_factory(person=person)
    application.approve(user)
    assert application.team == teams_set["ms_a"]
    transfer_person(person, teams_set["ms_b"])
    application.refresh_from_db(fields=["team"])
    assert application.team == teams_set["ms_a"]


def test_transfer_person__transfer_new_supporter_application(
    person_factory, teams_set, supporter_application_factory
):
    person = person_factory(home_team=teams_set["ms_a"])
    application = supporter_application_factory(person=person)
    assert application.team == teams_set["ms_a"]
    transfer_person(person, teams_set["ms_b"])
    application.refresh_from_db(fields=["team"])
    assert application.team == teams_set["ms_b"]


def test_transfer_person__transfer_inactive_supporter_application(
    person_factory, teams_set, supporter_application_factory
):
    person = person_factory(home_team=teams_set["ms_a"])
    application = supporter_application_factory(person=person)
    application.status = SupporterApplication.Status.INACTIVE
    application.save()
    assert application.team == teams_set["ms_a"]
    transfer_person(person, teams_set["ms_b"])
    application.refresh_from_db(fields=["team"])
    assert application.team == teams_set["ms_b"]


def test_transfer_person__keep_cancelled_supporter_application(
    person_factory, teams_set, supporter_application_factory, user
):
    person = person_factory(home_team=teams_set["ms_a"])
    application = supporter_application_factory(person=person)
    application.cancel(user)
    assert application.team == teams_set["ms_a"]
    transfer_person(person, teams_set["ms_b"])
    application.refresh_from_db(fields=["team"])
    assert application.team == teams_set["ms_a"]


def test_transfer_person__keep_approved_supporter_application(
    person_factory, teams_set, supporter_application_factory, user
):
    person = person_factory(home_team=teams_set["ms_a"])
    application = supporter_application_factory(person=person)
    application.approve(user)
    assert application.team == teams_set["ms_a"]
    transfer_person(person, teams_set["ms_b"])
    application.refresh_from_db(fields=["team"])
    assert application.team == teams_set["ms_a"]


def test_transfer_person__transfer_new_membership_application(
    person_factory, teams_set, membership_application_factory
):
    person = person_factory(home_team=teams_set["ms_a"])
    application = membership_application_factory(person=person)
    assert application.team == teams_set["ms_a"]
    transfer_person(person, teams_set["ms_b"])
    application.refresh_from_db(fields=["team"])
    assert application.team == teams_set["ms_b"]


def test_transfer_person__transfer_inactive_membership_application(
    person_factory, teams_set, membership_application_factory
):
    person = person_factory(home_team=teams_set["ms_a"])
    application = membership_application_factory(person=person)
    application.status = MembershipApplication.Status.INACTIVE
    application.save()
    assert application.team == teams_set["ms_a"]
    transfer_person(person, teams_set["ms_b"])
    application.refresh_from_db(fields=["team"])
    assert application.team == teams_set["ms_b"]


def test_transfer_person__keep_cancelled_membership_application(
    person_factory, teams_set, membership_application_factory, user
):
    person = person_factory(home_team=teams_set["ms_a"])
    application = membership_application_factory(person=person)
    application.cancel(user)
    assert application.team == teams_set["ms_a"]
    transfer_person(person, teams_set["ms_b"])
    application.refresh_from_db(fields=["team"])
    assert application.team == teams_set["ms_a"]


def test_transfer_person__keep_approved_membership_application(
    person_factory, teams_set, membership_application_factory, user
):
    person = person_factory(home_team=teams_set["ms_a"])
    application = membership_application_factory(person=person)
    application.approve(user, None)
    assert application.team == teams_set["ms_a"]
    transfer_person(person, teams_set["ms_b"])
    application.refresh_from_db(fields=["team"])
    assert application.team == teams_set["ms_a"]


def test_transfer_person__keep_done_membership_application(
    person_factory, teams_set, membership_application_factory, user
):
    person = person_factory(home_team=teams_set["ms_a"])
    application = membership_application_factory(person=person)
    application.approve(user, None)
    application.confirm(user)
    assert application.team == teams_set["ms_a"]
    transfer_person(person, teams_set["ms_b"])
    application.refresh_from_db(fields=["team"])
    assert application.team == teams_set["ms_a"]


# namátkový test několika variant
@pytest.mark.parametrize("type", [Team.Type.KS, Team.Type.MF, Team.Type.TEAM])
def test_create_default_district_teams__wrong_type(type, team_factory):
    team = team_factory(type=type)
    with pytest.raises(ValueError):
        create_default_district_teams(team)


def test_create_default_district_teams__wrong_prefix(team_factory):
    team = team_factory(type=Team.Type.MS, name="MSko Nové")
    with pytest.raises(ValueError):
        create_default_district_teams(team)


def test_create_default_district_teams(team_factory):
    team = team_factory(type=Team.Type.MS, name="MS Nové")
    create_default_district_teams(team)
    assert Team.objects.filter(type=Team.Type.MF, parent=team, name="MF Nové").exists()
    assert Team.objects.filter(
        type=Team.Type.PMS, parent=team, name="PMS Nové"
    ).exists()
    assert Team.objects.filter(
        type=Team.Type.MS_REGP, parent=team, name="RegP Nové"
    ).exists()
