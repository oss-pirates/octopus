import pytest

from organization.models import TeamMembership
from people.models import Person, PersonEvent

pytestmark = pytest.mark.django_db


def assert_member(person, teams, team_names):
    for name in team_names:
        assert TeamMembership.objects.filter(
            person=person,
            team=teams[name],
            role=TeamMembership.MEMBER,
            is_suspended=False,
        ).exists()
    assert TeamMembership.objects.filter(is_suspended=False).count() == len(team_names)


def assert_suspended(person, teams, team_names):
    for name in team_names:
        assert TeamMembership.objects.filter(
            person=person,
            team=teams[name],
            role=TeamMembership.MEMBER,
            is_suspended=True,
        ).exists()
    assert TeamMembership.objects.filter(is_suspended=True).count() == len(team_names)


def test_process_team_membership__supporter_begin__home_region(
    person_factory, person_event_factory, teams_set
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_member(person, teams_set, ["regp_ks_a", "regp"])
    assert_suspended(person, teams_set, [])


def test_process_team_membership__supporter_begin__home_district(
    person_factory, person_event_factory, teams_set
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_member(person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"])
    assert_suspended(person, teams_set, [])


def test_process_team_membership__supporter_end(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(person, teams_set, ["regp_ms_a", "regp_ks_a", "regp", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_END
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, [])


def test_process_team_membership__supporter_end_unverified(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(person, teams_set, ["regp_ms_a", "regp_ks_a", "regp", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_END_UNVERIFIED
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, [])


def test_process_team_membership__supporter_suspension_begin(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(person, teams_set, ["regp_ms_a", "regp_ks_a", "regp", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"])


def test_process_team_membership__supporter_suspension_end__home_region(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(person, teams_set, ["regp_ks_a", "regp", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, ["regp_ks_a", "regp"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_END
    )
    assert_member(person, teams_set, ["regp_ks_a", "regp", "some_team"])
    assert_suspended(person, teams_set, [])


def test_process_team_membership__supporter_suspension_end__home_district(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(person, teams_set, ["regp_ms_a", "regp_ks_a", "regp", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_END
    )
    assert_member(person, teams_set, ["regp_ms_a", "regp_ks_a", "regp", "some_team"])
    assert_suspended(person, teams_set, [])


def test_process_team_membership__membership_begin__home_region(
    person_factory, person_event_factory, teams_set
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_member(person, teams_set, ["kf_a", "cf"])
    assert_suspended(person, teams_set, [])


def test_process_team_membership__membership_begin__home_district(
    person_factory, person_event_factory, teams_set
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"])
    assert_suspended(person, teams_set, [])


def test_process_team_membership__membership_end__former_citizen(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_END
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, [])


def test_process_team_membership__membership_end__former_supporter(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(person, teams_set, ["regp_ms_a", "regp_ks_a", "regp", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_END
    )
    assert_member(person, teams_set, ["regp_ms_a", "regp_ks_a", "regp", "some_team"])
    assert_suspended(person, teams_set, [])


def test_process_team_membership__suspension_begin(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"])


def test_process_team_membership__suspension_payment(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"])


def test_process_team_membership__suspension_end(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_END
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf", "some_team"])
    assert_suspended(person, teams_set, [])


def test_process_team_membership__suspension_payment_end(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT_END
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf", "some_team"])
    assert_suspended(person, teams_set, [])


def test_process_team_membership__suspension_end__wath_payment_suspension(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_END
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"])


def test_process_team_membership__suspension_payment_end__with_other_suspension(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT_END
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"])


def test_process_team_membership__membership_expulsed(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_EXPULSED
    )
    assert_member(person, teams_set, ["some_team"])
    assert_suspended(person, teams_set, [])


def test_process_team_membership__death(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    team_membership_factory(person=person, team=teams_set["some_team"])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(person, teams_set, ["regp_ms_a", "regp_ks_a", "regp", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf", "some_team"])
    assert_suspended(person, teams_set, [])
    person_event_factory(person=person, date=next(date_gen), event=PersonEvent.DEATH)
    assert_member(person, teams_set, [])
    assert_suspended(person, teams_set, [])
