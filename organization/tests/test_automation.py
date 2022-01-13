from datetime import date

import pytest
from dateutil.relativedelta import relativedelta
from faker import Faker

from organization.models import TeamMembership
from people.models import Person, PersonEvent

from ..automation import transfer_membership

pytestmark = pytest.mark.django_db

fake = Faker()


def assert_member(person, teams, team_names, started_at=None, ended_at=None):
    for name in team_names:
        assert TeamMembership.objects.filter(
            person=person,
            team=teams[name],
            role=TeamMembership.MEMBER,
            is_suspended=False,
            started_at=started_at,
            ended_at=ended_at,
        ).exists()


def assert_suspended(person, teams, team_names, started_at=None, ended_at=None):
    for name in team_names:
        assert TeamMembership.objects.filter(
            person=person,
            team=teams[name],
            role=TeamMembership.MEMBER,
            is_suspended=True,
            started_at=started_at,
            ended_at=ended_at,
        ).exists()


def setup_unrelated_memberships(person, teams_set, team_membership_factory):
    # date_gen pro testy začíná v roce 2020 a PersonEvent factory má default
    # fake.date_this_decade proto tohle bude bezpečně starší
    regp_started_at = date(1999, 1, 1)
    regp_ended_at = date(1999, 2, 1)
    member_started_at = date(1999, 3, 1)
    member_ended_at = date(1999, 4, 1)
    team_started_at = date(1999, 5, 1)
    team_ended_at = date(1999, 6, 1)
    team_membership_factory(
        person=person,
        team=teams_set["regp_ms_a"],
        started_at=regp_started_at,
        ended_at=regp_ended_at,
    )
    team_membership_factory(
        person=person,
        team=teams_set["regp_ks_a"],
        started_at=regp_started_at,
        ended_at=regp_ended_at,
    )
    team_membership_factory(
        person=person,
        team=teams_set["regp"],
        started_at=regp_started_at,
        ended_at=regp_ended_at,
    )
    team_membership_factory(
        person=person,
        team=teams_set["mf_a"],
        started_at=member_started_at,
        ended_at=member_ended_at,
    )
    team_membership_factory(
        person=person,
        team=teams_set["kf_a"],
        started_at=member_started_at,
        ended_at=member_ended_at,
    )
    team_membership_factory(
        person=person,
        team=teams_set["cf"],
        started_at=member_started_at,
        ended_at=member_ended_at,
    )
    team_membership_factory(
        person=person,
        team=teams_set["team_ks_b"],
        started_at=team_started_at,
        ended_at=team_ended_at,
    )
    team_membership_factory(person=person, team=teams_set["some_team"])


def assert_unrelated_memberships(person, teams_set, some_team_ended_at=None):
    assert_member(
        person,
        teams_set,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=date(1999, 1, 1),
        ended_at=date(1999, 2, 1),
    )
    assert_member(
        person,
        teams_set,
        ["mf_a", "kf_a", "cf"],
        started_at=date(1999, 3, 1),
        ended_at=date(1999, 4, 1),
    )
    assert_member(
        person,
        teams_set,
        ["team_ks_b"],
        started_at=date(1999, 5, 1),
        ended_at=date(1999, 6, 1),
    )
    assert_member(person, teams_set, ["some_team"], ended_at=some_team_ended_at)


def assert_person_teams(person, teams_set, home_team, region, district):
    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.home_team == (teams_set[home_team] if home_team else None)
    assert person.region == (teams_set[region] if region else None)
    assert person.district == (teams_set[district] if district else None)


def test_process_team_membership__supporter_begin__home_region(
    person_factory, person_event_factory, teams_set, team_membership_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event = person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_member(person, teams_set, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__supporter_begin__home_district(
    person_factory, person_event_factory, teams_set, team_membership_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event = person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_member(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__supporter_begin__home_void(
    person_factory, person_event_factory, teams_set, team_membership_factory
):
    person = person_factory(status=Person.PERSON, home_team=None)
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event = person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_member(person, teams_set, ["regp"], started_at=event.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__supporter_end(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(
        person,
        teams_set,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    event2 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_END
    )
    assert_member(
        person,
        teams_set,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__supporter_end_unverified(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(
        person,
        teams_set,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    event2 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_END_UNVERIFIED
    )
    assert_member(
        person,
        teams_set,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__supporter_suspension_begin(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_suspended(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__supporter_suspension_end__home_region(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(person, teams_set, ["regp_ks_a", "regp"], started_at=event1.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_suspended(person, teams_set, ["regp_ks_a", "regp"], started_at=event1.date)
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_END
    )
    assert_member(person, teams_set, ["regp_ks_a", "regp"], started_at=event1.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__supporter_suspension_end__home_district(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_suspended(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_END
    )
    assert_member(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__membership_begin__home_region(
    person_factory, person_event_factory, teams_set, team_membership_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_member(person, teams_set, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__membership_begin__home_district(
    person_factory, person_event_factory, teams_set, team_membership_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__membership_begin__home_void(
    person_factory, person_event_factory, teams_set, team_membership_factory
):
    person = person_factory(status=Person.PERSON, home_team=None)
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_member(person, teams_set, ["cf"], started_at=event.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__membership_end__former_citizen(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    event2 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_END
    )
    assert_member(
        person,
        teams_set,
        ["mf_a", "kf_a", "cf"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__membership_end__former_supporter(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    event2 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(
        person,
        teams_set,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event2.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    event3 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_END
    )
    assert_member(
        person,
        teams_set,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_member(
        person,
        teams_set,
        ["mf_a", "kf_a", "cf"],
        started_at=event2.date,
        ended_at=event3.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__suspension_begin(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__suspension_payment(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT
    )
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__suspension_end(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_END
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__suspension_payment_end(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT
    )
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT_END
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__suspension_end__with_payment_suspension(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT
    )
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_END
    )
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__suspension_payment_end__with_other_suspension(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT
    )
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_unrelated_memberships(person, teams_set)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_PAYMENT_END
    )
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__membership_expulsed(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    event2 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_EXPULSED
    )
    assert_member(
        person,
        teams_set,
        ["mf_a", "kf_a", "cf"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)


def test_process_team_membership__death__supporter(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    assert_member(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    event2 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.DEATH
    )
    assert_member(
        person,
        teams_set,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set, event2.date - relativedelta(days=1))


def test_process_team_membership__death__member(
    person_factory, person_event_factory, teams_set, team_membership_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set)

    event2 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.DEATH
    )
    assert_member(
        person,
        teams_set,
        ["mf_a", "kf_a", "cf"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, [])
    assert_unrelated_memberships(person, teams_set, event2.date - relativedelta(days=1))


@pytest.mark.parametrize(
    "status",
    [
        Person.PERSON,
        Person.MEMBER,
        Person.SUSPENDED_MEMBER,
        Person.SUPPORTER,
        Person.SUSPENDED_SUPPORTER,
    ],
)
def test_transfer_membership__does_not_affect_other_memberships(
    status, person_factory, teams_set, team_membership_factory
):
    person = person_factory(status=status, home_team=teams_set["ms_a"])
    setup_unrelated_memberships(person, teams_set, team_membership_factory)
    transfer_membership(person, teams_set["ms_b"], fake.date_this_decade())
    assert_unrelated_memberships(person, teams_set)


# jen namátkovej test pro jistotu, ošetřuje to Person.save()
@pytest.mark.parametrize("team_id", ["mf_b", "kf_b", "some_team", "pks_a"])
def test_transfer_membership__wrong_team_type(person_factory, teams_set, team_id):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    with pytest.raises(ValueError):
        transfer_membership(person, teams_set[team_id], fake.date_this_decade())


def test_transfer_membership__person(person_factory, teams_set):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    assert person.region == teams_set["ks_a"]
    assert person.district == teams_set["ms_a"]
    transfer_membership(person, teams_set["ms_b"], fake.date_this_decade())
    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.home_team == teams_set["ms_b"]
    assert person.region == teams_set["ks_b"]
    assert person.district == teams_set["ms_b"]


def test_transfer_membership__person__void_to_region(person_factory, teams_set):
    person = person_factory(status=Person.PERSON, home_team=None)
    assert person.region is None
    assert person.district is None
    transfer_membership(person, teams_set["ks_b"], fake.date_this_decade())
    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.home_team == teams_set["ks_b"]
    assert person.region == teams_set["ks_b"]
    assert person.district is None


def test_transfer_membership__person__void_to_district(person_factory, teams_set):
    person = person_factory(status=Person.PERSON, home_team=None)
    assert person.region is None
    assert person.district is None
    transfer_membership(person, teams_set["ms_b"], fake.date_this_decade())
    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.home_team == teams_set["ms_b"]
    assert person.region == teams_set["ks_b"]
    assert person.district == teams_set["ms_b"]


def test_transfer_membership__supporter__district_to_district__same_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_member(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_a2"], transfer_date)

    assert_person_teams(person, teams_set, "ms_a2", "ks_a", "ms_a2")
    assert_member(person, teams_set, ["regp_ks_a", "regp"], started_at=event.date)
    assert_member(
        person,
        teams_set,
        ["regp_ms_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_set, ["regp_ms_a2"], started_at=transfer_date)
    assert_suspended(person, teams_set, [])


def test_transfer_membership__supporter__district_to_district__other_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_member(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_b"], transfer_date)

    assert_person_teams(person, teams_set, "ms_b", "ks_b", "ms_b")
    assert_member(person, teams_set, ["regp"], started_at=event.date)
    assert_member(
        person,
        teams_set,
        ["regp_ms_a", "regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(
        person, teams_set, ["regp_ms_b", "regp_ks_b"], started_at=transfer_date
    )
    assert_suspended(person, teams_set, [])


def test_transfer_membership__supporter__district_to_region__same_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_member(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_a"], transfer_date)

    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_member(person, teams_set, ["regp_ks_a", "regp"], started_at=event.date)
    assert_member(
        person,
        teams_set,
        ["regp_ms_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, [])


def test_transfer_membership__supporter__district_to_region__other_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_member(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_b"], transfer_date)

    assert_person_teams(person, teams_set, "ks_b", "ks_b", None)
    assert_member(person, teams_set, ["regp"], started_at=event.date)
    assert_member(
        person,
        teams_set,
        ["regp_ms_a", "regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_set, ["regp_ks_b"], started_at=transfer_date)
    assert_suspended(person, teams_set, [])


def test_transfer_membership__supporter__region_to_district__same_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    event = person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_member(person, teams_set, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_a"], transfer_date)

    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_set, ["regp_ks_a", "regp"], started_at=event.date)
    assert_member(person, teams_set, ["regp_ms_a"], started_at=transfer_date)
    assert_suspended(person, teams_set, [])


def test_transfer_membership__supporter__region_to_district__other_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    event = person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_member(person, teams_set, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_b"], transfer_date)

    assert_person_teams(person, teams_set, "ms_b", "ks_b", "ms_b")
    assert_member(person, teams_set, ["regp"], started_at=event.date)
    assert_member(
        person,
        teams_set,
        ["regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(
        person, teams_set, ["regp_ms_b", "regp_ks_b"], started_at=transfer_date
    )
    assert_suspended(person, teams_set, [])


def test_transfer_membership__supporter__region_to_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    event = person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_member(person, teams_set, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_b"], transfer_date)

    assert_person_teams(person, teams_set, "ks_b", "ks_b", None)
    assert_member(person, teams_set, ["regp"], started_at=event.date)
    assert_member(
        person,
        teams_set,
        ["regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_set, ["regp_ks_b"], started_at=transfer_date)
    assert_suspended(person, teams_set, [])


def test_transfer_membership__supporter__void_to_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=None)
    event = person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_set, None, None, None)
    assert_member(person, teams_set, ["regp"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_b"], transfer_date)

    assert_person_teams(person, teams_set, "ks_b", "ks_b", None)
    assert_member(person, teams_set, ["regp"], started_at=event.date)
    assert_member(person, teams_set, ["regp_ks_b"], started_at=transfer_date)
    assert_suspended(person, teams_set, [])


def test_transfer_membership__supporter__void_to_district(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=None)
    event = person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_set, None, None, None)
    assert_member(person, teams_set, ["regp"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_b"], transfer_date)

    assert_person_teams(person, teams_set, "ms_b", "ks_b", "ms_b")
    assert_member(person, teams_set, ["regp"], started_at=event.date)
    assert_member(
        person, teams_set, ["regp_ks_b", "regp_ms_b"], started_at=transfer_date
    )
    assert_suspended(person, teams_set, [])


def test_transfer_membership__suspended_supporter__district_to_district__same_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_suspended(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_a2"], transfer_date)

    assert_person_teams(person, teams_set, "ms_a2", "ks_a", "ms_a2")
    assert_suspended(person, teams_set, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(
        person,
        teams_set,
        ["regp_ms_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, ["regp_ms_a2"], started_at=transfer_date)
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_supporter__district_to_district__other_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_suspended(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_b"], transfer_date)

    assert_person_teams(person, teams_set, "ms_b", "ks_b", "ms_b")
    assert_suspended(person, teams_set, ["regp"], started_at=event.date)
    assert_suspended(
        person,
        teams_set,
        ["regp_ms_a", "regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(
        person, teams_set, ["regp_ms_b", "regp_ks_b"], started_at=transfer_date
    )
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_supporter__district_to_region__same_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_suspended(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_a"], transfer_date)

    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_suspended(person, teams_set, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(
        person,
        teams_set,
        ["regp_ms_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_supporter__district_to_region__other_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_suspended(
        person, teams_set, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_b"], transfer_date)

    assert_person_teams(person, teams_set, "ks_b", "ks_b", None)
    assert_suspended(person, teams_set, ["regp"], started_at=event.date)
    assert_suspended(
        person,
        teams_set,
        ["regp_ms_a", "regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, ["regp_ks_b"], started_at=transfer_date)
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_supporter__region_to_district__same_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_suspended(person, teams_set, ["regp_ks_a", "regp"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_a"], transfer_date)

    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_set, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(person, teams_set, ["regp_ms_a"], started_at=transfer_date)
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_supporter__region_to_district__other_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_suspended(person, teams_set, ["regp_ks_a", "regp"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_b"], transfer_date)

    assert_person_teams(person, teams_set, "ms_b", "ks_b", "ms_b")
    assert_suspended(person, teams_set, ["regp"], started_at=event.date)
    assert_suspended(
        person,
        teams_set,
        ["regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(
        person, teams_set, ["regp_ms_b", "regp_ks_b"], started_at=transfer_date
    )
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_supporter__region_to_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_suspended(person, teams_set, ["regp_ks_a", "regp"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_b"], transfer_date)

    assert_person_teams(person, teams_set, "ks_b", "ks_b", None)
    assert_suspended(person, teams_set, ["regp"], started_at=event.date)
    assert_suspended(
        person,
        teams_set,
        ["regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, ["regp_ks_b"], started_at=transfer_date)
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_supporter__void_to_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=None)
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, None, None, None)
    assert_suspended(person, teams_set, ["regp"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_b"], transfer_date)

    assert_person_teams(person, teams_set, "ks_b", "ks_b", None)
    assert_suspended(person, teams_set, ["regp"], started_at=event.date)
    assert_suspended(person, teams_set, ["regp_ks_b"], started_at=transfer_date)
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_supporter__void_to_district(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=None)
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, None, None, None)
    assert_suspended(person, teams_set, ["regp"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_a"], transfer_date)

    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_set, ["regp"], started_at=event.date)
    assert_suspended(
        person, teams_set, ["regp_ks_a", "regp_ms_a"], started_at=transfer_date
    )
    assert_member(person, teams_set, [])


def test_transfer_membership__member__district_to_district__same_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_a2"], transfer_date)

    assert_person_teams(person, teams_set, "ms_a2", "ks_a", "ms_a2")
    assert_member(person, teams_set, ["kf_a", "cf"], started_at=event.date)
    assert_member(
        person,
        teams_set,
        ["mf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_set, ["mf_a2"], started_at=transfer_date)
    assert_suspended(person, teams_set, [])


def test_transfer_membership__member__district_to_district__other_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_b"], transfer_date)

    assert_person_teams(person, teams_set, "ms_b", "ks_b", "ms_b")
    assert_member(person, teams_set, ["cf"], started_at=event.date)
    assert_member(
        person,
        teams_set,
        ["mf_a", "kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_set, ["mf_b", "kf_b"], started_at=transfer_date)
    assert_suspended(person, teams_set, [])


def test_transfer_membership__member__district_to_region__same_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_a"], transfer_date)

    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_member(person, teams_set, ["kf_a", "cf"], started_at=event.date)
    assert_member(
        person,
        teams_set,
        ["mf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, [])


def test_transfer_membership__member__district_to_region__other_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_b"], transfer_date)

    assert_person_teams(person, teams_set, "ks_b", "ks_b", None)
    assert_member(person, teams_set, ["cf"], started_at=event.date)
    assert_member(
        person,
        teams_set,
        ["mf_a", "kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_set, ["kf_b"], started_at=transfer_date)
    assert_suspended(person, teams_set, [])


def test_transfer_membership__member__region_to_district__same_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_member(person, teams_set, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_a"], transfer_date)

    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_set, ["kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_set, ["mf_a"], started_at=transfer_date)
    assert_suspended(person, teams_set, [])


def test_transfer_membership__member__region_to_district__other_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_member(person, teams_set, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_b"], transfer_date)

    assert_person_teams(person, teams_set, "ms_b", "ks_b", "ms_b")
    assert_member(person, teams_set, ["cf"], started_at=event.date)
    assert_member(
        person,
        teams_set,
        ["kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_set, ["mf_b", "kf_b"], started_at=transfer_date)
    assert_suspended(person, teams_set, [])


def test_transfer_membership__member__region_to_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_member(person, teams_set, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_b"], transfer_date)

    assert_person_teams(person, teams_set, "ks_b", "ks_b", None)
    assert_member(person, teams_set, ["cf"], started_at=event.date)
    assert_member(
        person,
        teams_set,
        ["kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_set, ["kf_b"], started_at=transfer_date)
    assert_suspended(person, teams_set, [])


def test_transfer_membership__member__void_to_region(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=None)
    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_person_teams(person, teams_set, None, None, None)
    assert_member(person, teams_set, ["cf"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_b"], transfer_date)

    assert_person_teams(person, teams_set, "ks_b", "ks_b", None)
    assert_member(person, teams_set, ["cf"], started_at=event.date)
    assert_member(person, teams_set, ["kf_b"], started_at=transfer_date)
    assert_suspended(person, teams_set, [])


def test_transfer_membership__member__void_to_district(
    person_factory, teams_set, person_event_factory
):
    person = person_factory(status=Person.PERSON, home_team=None)
    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    assert_person_teams(person, teams_set, None, None, None)
    assert_member(person, teams_set, ["cf"], started_at=event.date)
    assert_suspended(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_a"], transfer_date)

    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_set, ["cf"], started_at=event.date)
    assert_member(person, teams_set, ["kf_a", "mf_a"], started_at=transfer_date)
    assert_suspended(person, teams_set, [])


def test_transfer_membership__suspended_member__district_to_district__same_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_a2"], transfer_date)

    assert_person_teams(person, teams_set, "ms_a2", "ks_a", "ms_a2")
    assert_suspended(person, teams_set, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(
        person,
        teams_set,
        ["mf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, ["mf_a2"], started_at=transfer_date)
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_member__district_to_district__other_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_b"], transfer_date)

    assert_person_teams(person, teams_set, "ms_b", "ks_b", "ms_b")
    assert_suspended(person, teams_set, ["cf"], started_at=event.date)
    assert_suspended(
        person,
        teams_set,
        ["mf_a", "kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, ["mf_b", "kf_b"], started_at=transfer_date)
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_member__district_to_region__same_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_a"], transfer_date)

    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_suspended(person, teams_set, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(
        person,
        teams_set,
        ["mf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_member__district_to_region__other_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_set, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_b"], transfer_date)

    assert_person_teams(person, teams_set, "ks_b", "ks_b", None)
    assert_suspended(person, teams_set, ["cf"], started_at=event.date)
    assert_suspended(
        person,
        teams_set,
        ["mf_a", "kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, ["kf_b"], started_at=transfer_date)
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_member__region_to_district__same_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_suspended(person, teams_set, ["kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_a"], transfer_date)

    assert_person_teams(person, teams_set, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_set, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_set, ["mf_a"], started_at=transfer_date)
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_member__region_to_district__other_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_suspended(person, teams_set, ["kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_b"], transfer_date)

    assert_person_teams(person, teams_set, "ms_b", "ks_b", "ms_b")
    assert_suspended(person, teams_set, ["cf"], started_at=event.date)
    assert_suspended(
        person,
        teams_set,
        ["kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, ["mf_b", "kf_b"], started_at=transfer_date)
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_member__region_to_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ks_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, "ks_a", "ks_a", None)
    assert_suspended(person, teams_set, ["kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_b"], transfer_date)

    assert_person_teams(person, teams_set, "ks_b", "ks_b", None)
    assert_suspended(person, teams_set, ["cf"], started_at=event.date)
    assert_suspended(
        person,
        teams_set,
        ["kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_set, ["kf_b"], started_at=transfer_date)
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_member__void_to_region(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=None)
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, None, None, None)
    assert_suspended(person, teams_set, ["cf"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ks_b"], transfer_date)

    assert_person_teams(person, teams_set, "ks_b", "ks_b", None)
    assert_suspended(person, teams_set, ["cf"], started_at=event.date)
    assert_suspended(person, teams_set, ["kf_b"], started_at=transfer_date)
    assert_member(person, teams_set, [])


def test_transfer_membership__suspended_member__void_to_district(
    person_factory, teams_set, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON, home_team=None)
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_set, None, None, None)
    assert_suspended(person, teams_set, ["cf"], started_at=event.date)
    assert_member(person, teams_set, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_set["ms_b"], transfer_date)

    assert_person_teams(person, teams_set, "ms_b", "ks_b", "ms_b")
    assert_suspended(person, teams_set, ["cf"], started_at=event.date)
    assert_suspended(person, teams_set, ["kf_b", "mf_b"], started_at=transfer_date)
    assert_member(person, teams_set, [])
