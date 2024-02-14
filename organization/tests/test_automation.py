from datetime import date
from functools import partial

import pytest
from dateutil.relativedelta import relativedelta
from faker import Faker

from organization.models import TeamMembership
from people.models import Person, PersonEvent

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture(autouse=True)
def automock_process_team_membership():
    pass


def assert_member(
    person,
    teams,
    team_names,
    started_at=None,
    ended_at=None,
    *,
    role=TeamMembership.Role.MEMBER,
    is_suspended=False
):
    if team_names:
        for name in team_names:
            assert TeamMembership.objects.filter(
                person=person,
                team=teams[name],
                role=role,
                is_suspended=is_suspended,
                started_at=started_at,
                ended_at=ended_at,
            ).exists()
    else:
        assert not TeamMembership.objects.filter(
            person=person,
            role=role,
            is_suspended=is_suspended,
            started_at=started_at,
            ended_at=ended_at,
        ).exists()


assert_suspended = partial(assert_member, is_suspended=True)
assert_guest = partial(assert_member, role=TeamMembership.Role.GUEST_MEMBER)
assert_suspended_guest = partial(
    assert_member, role=TeamMembership.Role.GUEST_MEMBER, is_suspended=True
)


def setup_unrelated_memberships(person, teams_extra, team_membership_factory):
    # date_gen pro testy začíná v roce 2020 a PersonEvent factory má default
    # fake.date_this_decade proto tohle bude bezpečně starší
    regp_started_at = date(1999, 1, 1)
    regp_ended_at = date(1999, 2, 1)
    member_started_at = date(1999, 3, 1)
    member_ended_at = date(1999, 4, 1)
    team_started_at = date(1999, 5, 1)
    team_ended_at = date(1999, 6, 1)
    guest_started_at = date(1999, 3, 10)
    guest_ended_at = date(1999, 3, 20)
    team_membership_factory(
        person=person,
        team=teams_extra["regp_ms_a"],
        started_at=regp_started_at,
        ended_at=regp_ended_at,
    )
    team_membership_factory(
        person=person,
        team=teams_extra["regp_ks_a"],
        started_at=regp_started_at,
        ended_at=regp_ended_at,
    )
    team_membership_factory(
        person=person,
        team=teams_extra["regp"],
        started_at=regp_started_at,
        ended_at=regp_ended_at,
    )
    team_membership_factory(
        person=person,
        team=teams_extra["mf_a"],
        started_at=member_started_at,
        ended_at=member_ended_at,
    )
    team_membership_factory(
        person=person,
        team=teams_extra["kf_a"],
        started_at=member_started_at,
        ended_at=member_ended_at,
    )
    team_membership_factory(
        person=person,
        team=teams_extra["cf"],
        started_at=member_started_at,
        ended_at=member_ended_at,
    )
    team_membership_factory(
        person=person,
        team=teams_extra["team_ks_b"],
        started_at=team_started_at,
        ended_at=team_ended_at,
    )
    team_membership_factory(
        person=person,
        team=teams_extra["some_team"],
        started_at=team_started_at,
    )
    team_membership_factory(
        person=person,
        team=teams_extra["kf_b"],
        started_at=guest_started_at,
        ended_at=guest_ended_at,
        role=TeamMembership.Role.GUEST_MEMBER,
    )


def assert_unrelated_memberships(person, teams_extra, some_team_ended_at=None):
    assert_member(
        person,
        teams_extra,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=date(1999, 1, 1),
        ended_at=date(1999, 2, 1),
    )
    assert_member(
        person,
        teams_extra,
        ["mf_a", "kf_a", "cf"],
        started_at=date(1999, 3, 1),
        ended_at=date(1999, 4, 1),
    )
    assert_member(
        person,
        teams_extra,
        ["team_ks_b"],
        started_at=date(1999, 5, 1),
        ended_at=date(1999, 6, 1),
    )
    assert_member(
        person,
        teams_extra,
        ["some_team"],
        started_at=date(1999, 5, 1),
        ended_at=some_team_ended_at,
    )
    assert_guest(
        person,
        teams_extra,
        ["kf_b"],
        started_at=date(1999, 3, 10),
        ended_at=date(1999, 3, 20),
    )


def assert_person_teams(
    person, teams_extra, home_team, region, district, guest_team=None
):
    person.refresh_from_db(fields=["home_team", "region", "district", "guest_team"])
    assert person.home_team == (teams_extra[home_team] if home_team else None)
    assert person.region == (teams_extra[region] if region else None)
    assert person.district == (teams_extra[district] if district else None)
    assert person.guest_team == (teams_extra[guest_team] if guest_team else None)


def test_process_team_membership__supporter_begin__home_region(
    person_factory, person_event_factory, teams_extra, team_membership_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event = person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    assert_member(person, teams_extra, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__supporter_begin__home_district(
    person_factory, person_event_factory, teams_extra, team_membership_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event = person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    assert_member(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__supporter_begin__home_void(
    person_factory, person_event_factory, teams_extra, team_membership_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=None)
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event = person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    assert_member(person, teams_extra, ["regp"], started_at=event.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__supporter_end(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    assert_member(
        person,
        teams_extra,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    event2 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_END
    )
    assert_member(
        person,
        teams_extra,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__supporter_end_unverified(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    assert_member(
        person,
        teams_extra,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_END_UNVERIFIED,
    )
    assert_member(
        person,
        teams_extra,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__supporter_suspension_begin(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    assert_member(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert_suspended(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__supporter_suspension_end__home_region(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    assert_member(person, teams_extra, ["regp_ks_a", "regp"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert_suspended(person, teams_extra, ["regp_ks_a", "regp"], started_at=event1.date)
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_END,
    )
    assert_member(person, teams_extra, ["regp_ks_a", "regp"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__supporter_suspension_end__home_district(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    assert_member(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert_suspended(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_END,
    )
    assert_member(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__membership_begin__home_region(
    person_factory, person_event_factory, teams_extra, team_membership_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__membership_begin__home_district(
    person_factory, person_event_factory, teams_extra, team_membership_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__membership_begin__home_void(
    person_factory, person_event_factory, teams_extra, team_membership_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=None)
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["cf"], started_at=event.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__membership_end__former_citizen(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    event2 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_END
    )
    assert_member(
        person,
        teams_extra,
        ["mf_a", "kf_a", "cf"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__membership_end__former_supporter(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    assert_member(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    event2 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(
        person,
        teams_extra,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event2.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    event3 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_END
    )
    assert_member(
        person,
        teams_extra,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_member(
        person,
        teams_extra,
        ["mf_a", "kf_a", "cf"],
        started_at=event2.date,
        ended_at=event3.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__suspension_begin(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person.guest_team = teams_extra["ks_b"]
    person.save()
    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert_member(person, teams_extra, [])
    assert_suspended(
        person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date
    )
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__suspension_payment(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person.guest_team = teams_extra["ks_b"]
    person.save()
    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_PAYMENT
    )
    assert_member(person, teams_extra, [])
    assert_suspended(
        person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date
    )
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__suspension_end(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person.guest_team = teams_extra["ks_b"]
    person.save()
    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert_member(person, teams_extra, [])
    assert_suspended(
        person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date
    )
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_END
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__suspension_payment_end(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person.guest_team = teams_extra["ks_b"]
    person.save()
    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_PAYMENT
    )
    assert_member(person, teams_extra, [])
    assert_suspended(
        person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date
    )
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUSPENSION_PAYMENT_END,
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__suspension_end__with_payment_suspension(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person.guest_team = teams_extra["ks_b"]
    person.save()
    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert_member(person, teams_extra, [])
    assert_suspended(
        person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date
    )
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_PAYMENT
    )
    assert_member(person, teams_extra, [])
    assert_suspended(
        person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date
    )
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_END
    )
    assert_member(person, teams_extra, [])
    assert_suspended(
        person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date
    )
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__suspension_payment_end__with_other_suspension(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person.guest_team = teams_extra["ks_b"]
    person.save()
    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_PAYMENT
    )
    assert_member(person, teams_extra, [])
    assert_suspended(
        person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date
    )
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert_member(person, teams_extra, [])
    assert_suspended(
        person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date
    )
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_unrelated_memberships(person, teams_extra)

    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUSPENSION_PAYMENT_END,
    )
    assert_member(person, teams_extra, [])
    assert_suspended(
        person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date
    )
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__membership_expulsed(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    event2 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_EXPULSED
    )
    assert_member(
        person,
        teams_extra,
        ["mf_a", "kf_a", "cf"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


def test_process_team_membership__death__supporter(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    assert_member(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event1.date
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    event2 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.DEATH
    )
    assert_member(
        person,
        teams_extra,
        ["regp_ms_a", "regp_ks_a", "regp"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(
        person, teams_extra, event2.date - relativedelta(days=1)
    )


def test_process_team_membership__death__member(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    event2 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.DEATH
    )
    assert_member(
        person,
        teams_extra,
        ["mf_a", "kf_a", "cf"],
        started_at=event1.date,
        ended_at=event2.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(
        person, teams_extra, event2.date - relativedelta(days=1)
    )


def test_process_team_membership__guest_membership_begin__region(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None, None)

    person.guest_team = teams_extra["ks_b"]
    person.save()
    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert_member(person, teams_extra, ["kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["kf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None, "ks_b")


def test_process_team_membership__guest_membership_begin__district(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, [])
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a", None)

    person.guest_team = teams_extra["ms_b"]
    person.save()
    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["mf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a", "ms_b")


def test_process_team_membership__guest_membership_end(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person.guest_team = teams_extra["ms_b"]
    person.save()
    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["mf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a", "ms_b")

    event3 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.GUEST_MEMBERSHIP_END
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(
        person,
        teams_extra,
        ["mf_b"],
        started_at=event2.date,
        ended_at=event3.date - relativedelta(days=1),
    )
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a", None)


def test_process_team_membership__death__guest_member(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person.guest_team = teams_extra["ms_b"]
    person.save()
    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["mf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a", "ms_b")

    event3 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.DEATH
    )
    assert_member(
        person,
        teams_extra,
        ["mf_a", "kf_a", "cf"],
        started_at=event1.date,
        ended_at=event3.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(
        person,
        teams_extra,
        ["mf_b"],
        started_at=event2.date,
        ended_at=event3.date - relativedelta(days=1),
    )
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(
        person, teams_extra, event3.date - relativedelta(days=1)
    )
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a", None)


def test_process_team_membership__guest_member__membership_end(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person.guest_team = teams_extra["ms_b"]
    person.save()
    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["mf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a", "ms_b")

    event3 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_END
    )
    assert_member(
        person,
        teams_extra,
        ["mf_a", "kf_a", "cf"],
        started_at=event1.date,
        ended_at=event3.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(
        person,
        teams_extra,
        ["mf_b"],
        started_at=event2.date,
        ended_at=event3.date - relativedelta(days=1),
    )
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a", None)


def test_process_team_membership__guest_member__membership_expulsed(
    person_factory, person_event_factory, teams_extra, team_membership_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)

    event1 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person.guest_team = teams_extra["ms_b"]
    person.save()
    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["mf_b"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a", "ms_b")

    event3 = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_EXPULSED
    )
    assert_member(
        person,
        teams_extra,
        ["mf_a", "kf_a", "cf"],
        started_at=event1.date,
        ended_at=event3.date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, [])
    assert_guest(
        person,
        teams_extra,
        ["mf_b"],
        started_at=event2.date,
        ended_at=event3.date - relativedelta(days=1),
    )
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a", None)
