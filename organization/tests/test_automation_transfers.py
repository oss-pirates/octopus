import pytest
from dateutil.relativedelta import relativedelta
from faker import Faker

from people.models import Person, PersonEvent

from ..automation import transfer_membership
from .test_automation import (
    assert_guest,
    assert_member,
    assert_person_teams,
    assert_suspended,
    assert_suspended_guest,
    assert_unrelated_memberships,
    setup_unrelated_memberships,
)

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture(autouse=True)
def automock_process_team_membership():
    pass


@pytest.mark.parametrize(
    "status",
    [
        Person.Status.PERSON,
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_MEMBER,
        Person.Status.SUPPORTER,
        Person.Status.SUSPENDED_SUPPORTER,
    ],
)
def test_transfer_membership__does_not_affect_other_memberships(
    status, person_factory, teams_extra, team_membership_factory
):
    person = person_factory(status=status, home_team=teams_extra["ms_a"])
    setup_unrelated_memberships(person, teams_extra, team_membership_factory)
    transfer_membership(person, teams_extra["ms_b"], fake.date_this_decade())
    assert_unrelated_memberships(person, teams_extra)


def test_transfer_membership__does_not_affect_guest_membership(
    person_factory, teams_extra, team_membership_factory, person_event_factory, date_gen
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

    person.guest_team = teams_extra["ms_a2"]
    person.save()
    event2 = person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
    )
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event1.date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["mf_a2"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)

    transfer_date = event2.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_b"], transfer_date)

    assert_member(person, teams_extra, ["cf"], started_at=event1.date)
    assert_member(
        person,
        teams_extra,
        ["mf_a", "kf_a"],
        started_at=event1.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_extra, ["mf_b", "kf_b"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])
    assert_guest(person, teams_extra, ["mf_a2"], started_at=event2.date)
    assert_suspended_guest(person, teams_extra, [])
    assert_unrelated_memberships(person, teams_extra)


@pytest.mark.parametrize("team_id", ["mf_b", "kf_b", "some_team", "pks_a"])
def test_transfer_membership__wrong_team_type(person_factory, teams_extra, team_id):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    with pytest.raises(ValueError):
        transfer_membership(person, teams_extra[team_id], fake.date_this_decade())


@pytest.mark.parametrize("team_id", ["ms_b", "ks_b"])
def test_transfer_membership__same_as_guest_team(person_factory, teams_extra, team_id):
    person = person_factory(
        status=Person.Status.MEMBER,
        home_team=teams_extra["ms_a"],
        guest_team=teams_extra[team_id],
    )
    with pytest.raises(ValueError):
        transfer_membership(person, teams_extra[team_id], fake.date_this_decade())


def test_transfer_membership__collision_with_guest_team_as_region(
    person_factory, teams_extra
):
    person = person_factory(
        status=Person.Status.MEMBER,
        home_team=teams_extra["ms_a"],
        guest_team=teams_extra["ks_b"],
    )
    with pytest.raises(ValueError):
        transfer_membership(person, teams_extra["ms_b"], fake.date_this_decade())


def test_transfer_membership__person(person_factory, teams_extra):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    assert person.region == teams_extra["ks_a"]
    assert person.district == teams_extra["ms_a"]
    transfer_membership(person, teams_extra["ms_b"], fake.date_this_decade())
    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.home_team == teams_extra["ms_b"]
    assert person.region == teams_extra["ks_b"]
    assert person.district == teams_extra["ms_b"]


def test_transfer_membership__person__void_to_region(person_factory, teams_extra):
    person = person_factory(status=Person.Status.PERSON, home_team=None)
    assert person.region is None
    assert person.district is None
    transfer_membership(person, teams_extra["ks_b"], fake.date_this_decade())
    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.home_team == teams_extra["ks_b"]
    assert person.region == teams_extra["ks_b"]
    assert person.district is None


def test_transfer_membership__person__void_to_district(person_factory, teams_extra):
    person = person_factory(status=Person.Status.PERSON, home_team=None)
    assert person.region is None
    assert person.district is None
    transfer_membership(person, teams_extra["ms_b"], fake.date_this_decade())
    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.home_team == teams_extra["ms_b"]
    assert person.region == teams_extra["ks_b"]
    assert person.district == teams_extra["ms_b"]


def test_transfer_membership__supporter__district_to_district__same_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_member(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_a2"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_a2", "ks_a", "ms_a2")
    assert_member(person, teams_extra, ["regp_ks_a", "regp"], started_at=event.date)
    assert_member(
        person,
        teams_extra,
        ["regp_ms_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_extra, ["regp_ms_a2"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__supporter__district_to_district__other_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_member(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_b", "ks_b", "ms_b")
    assert_member(person, teams_extra, ["regp"], started_at=event.date)
    assert_member(
        person,
        teams_extra,
        ["regp_ms_a", "regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(
        person, teams_extra, ["regp_ms_b", "regp_ks_b"], started_at=transfer_date
    )
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__supporter__district_to_region__same_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_member(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_a"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_member(person, teams_extra, ["regp_ks_a", "regp"], started_at=event.date)
    assert_member(
        person,
        teams_extra,
        ["regp_ms_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__supporter__district_to_region__other_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_member(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_b", "ks_b", None)
    assert_member(person, teams_extra, ["regp"], started_at=event.date)
    assert_member(
        person,
        teams_extra,
        ["regp_ms_a", "regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_extra, ["regp_ks_b"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__supporter__region_to_district__same_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    event = person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_member(person, teams_extra, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_a"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_extra, ["regp_ks_a", "regp"], started_at=event.date)
    assert_member(person, teams_extra, ["regp_ms_a"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__supporter__region_to_district__other_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    event = person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_member(person, teams_extra, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_b", "ks_b", "ms_b")
    assert_member(person, teams_extra, ["regp"], started_at=event.date)
    assert_member(
        person,
        teams_extra,
        ["regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(
        person, teams_extra, ["regp_ms_b", "regp_ks_b"], started_at=transfer_date
    )
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__supporter__region_to_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    event = person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_member(person, teams_extra, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_b", "ks_b", None)
    assert_member(person, teams_extra, ["regp"], started_at=event.date)
    assert_member(
        person,
        teams_extra,
        ["regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_extra, ["regp_ks_b"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__supporter__void_to_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=None)
    event = person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_extra, None, None, None)
    assert_member(person, teams_extra, ["regp"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_b", "ks_b", None)
    assert_member(person, teams_extra, ["regp"], started_at=event.date)
    assert_member(person, teams_extra, ["regp_ks_b"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__supporter__void_to_district(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=None)
    event = person_event_factory(person=person, event=PersonEvent.Event.SUPPORTER_BEGIN)
    assert_person_teams(person, teams_extra, None, None, None)
    assert_member(person, teams_extra, ["regp"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_b", "ks_b", "ms_b")
    assert_member(person, teams_extra, ["regp"], started_at=event.date)
    assert_member(
        person, teams_extra, ["regp_ks_b", "regp_ms_b"], started_at=transfer_date
    )
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__suspended_supporter__district_to_district__same_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_suspended(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_a2"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_a2", "ks_a", "ms_a2")
    assert_suspended(person, teams_extra, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(
        person,
        teams_extra,
        ["regp_ms_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, ["regp_ms_a2"], started_at=transfer_date)
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_supporter__district_to_district__other_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_suspended(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_b", "ks_b", "ms_b")
    assert_suspended(person, teams_extra, ["regp"], started_at=event.date)
    assert_suspended(
        person,
        teams_extra,
        ["regp_ms_a", "regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(
        person, teams_extra, ["regp_ms_b", "regp_ks_b"], started_at=transfer_date
    )
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_supporter__district_to_region__same_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_suspended(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_a"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_suspended(person, teams_extra, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(
        person,
        teams_extra,
        ["regp_ms_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_supporter__district_to_region__other_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_suspended(
        person, teams_extra, ["regp_ms_a", "regp_ks_a", "regp"], started_at=event.date
    )
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_b", "ks_b", None)
    assert_suspended(person, teams_extra, ["regp"], started_at=event.date)
    assert_suspended(
        person,
        teams_extra,
        ["regp_ms_a", "regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, ["regp_ks_b"], started_at=transfer_date)
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_supporter__region_to_district__same_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_suspended(person, teams_extra, ["regp_ks_a", "regp"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_a"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_extra, ["regp_ks_a", "regp"], started_at=event.date)
    assert_suspended(person, teams_extra, ["regp_ms_a"], started_at=transfer_date)
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_supporter__region_to_district__other_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_suspended(person, teams_extra, ["regp_ks_a", "regp"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_b", "ks_b", "ms_b")
    assert_suspended(person, teams_extra, ["regp"], started_at=event.date)
    assert_suspended(
        person,
        teams_extra,
        ["regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(
        person, teams_extra, ["regp_ms_b", "regp_ks_b"], started_at=transfer_date
    )
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_supporter__region_to_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_suspended(person, teams_extra, ["regp_ks_a", "regp"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_b", "ks_b", None)
    assert_suspended(person, teams_extra, ["regp"], started_at=event.date)
    assert_suspended(
        person,
        teams_extra,
        ["regp_ks_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, ["regp_ks_b"], started_at=transfer_date)
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_supporter__void_to_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=None)
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert_person_teams(person, teams_extra, None, None, None)
    assert_suspended(person, teams_extra, ["regp"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_b", "ks_b", None)
    assert_suspended(person, teams_extra, ["regp"], started_at=event.date)
    assert_suspended(person, teams_extra, ["regp_ks_b"], started_at=transfer_date)
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_supporter__void_to_district(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=None)
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person,
        date=next(date_gen),
        event=PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    )
    assert_person_teams(person, teams_extra, None, None, None)
    assert_suspended(person, teams_extra, ["regp"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_a"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_extra, ["regp"], started_at=event.date)
    assert_suspended(
        person, teams_extra, ["regp_ks_a", "regp_ms_a"], started_at=transfer_date
    )
    assert_member(person, teams_extra, [])


def test_transfer_membership__member__district_to_district__same_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_a2"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_a2", "ks_a", "ms_a2")
    assert_member(person, teams_extra, ["kf_a", "cf"], started_at=event.date)
    assert_member(
        person,
        teams_extra,
        ["mf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_extra, ["mf_a2"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__member__district_to_district__other_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_b", "ks_b", "ms_b")
    assert_member(person, teams_extra, ["cf"], started_at=event.date)
    assert_member(
        person,
        teams_extra,
        ["mf_a", "kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_extra, ["mf_b", "kf_b"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__member__district_to_region__same_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_a"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_member(person, teams_extra, ["kf_a", "cf"], started_at=event.date)
    assert_member(
        person,
        teams_extra,
        ["mf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__member__district_to_region__other_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_b", "ks_b", None)
    assert_member(person, teams_extra, ["cf"], started_at=event.date)
    assert_member(
        person,
        teams_extra,
        ["mf_a", "kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_extra, ["kf_b"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__member__region_to_district__same_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_member(person, teams_extra, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_a"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_extra, ["kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_extra, ["mf_a"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__member__region_to_district__other_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_member(person, teams_extra, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_b", "ks_b", "ms_b")
    assert_member(person, teams_extra, ["cf"], started_at=event.date)
    assert_member(
        person,
        teams_extra,
        ["kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_extra, ["mf_b", "kf_b"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__member__region_to_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_member(person, teams_extra, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_b", "ks_b", None)
    assert_member(person, teams_extra, ["cf"], started_at=event.date)
    assert_member(
        person,
        teams_extra,
        ["kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_extra, ["kf_b"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__member__void_to_region(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=None)
    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_person_teams(person, teams_extra, None, None, None)
    assert_member(person, teams_extra, ["cf"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_b", "ks_b", None)
    assert_member(person, teams_extra, ["cf"], started_at=event.date)
    assert_member(person, teams_extra, ["kf_b"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__member__void_to_district(
    person_factory, teams_extra, person_event_factory
):
    person = person_factory(status=Person.Status.PERSON, home_team=None)
    event = person_event_factory(
        person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    assert_person_teams(person, teams_extra, None, None, None)
    assert_member(person, teams_extra, ["cf"], started_at=event.date)
    assert_suspended(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_a"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_member(person, teams_extra, ["cf"], started_at=event.date)
    assert_member(person, teams_extra, ["kf_a", "mf_a"], started_at=transfer_date)
    assert_suspended(person, teams_extra, [])


def test_transfer_membership__suspended_member__district_to_district__same_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_a2"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_a2", "ks_a", "ms_a2")
    assert_suspended(person, teams_extra, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(
        person,
        teams_extra,
        ["mf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, ["mf_a2"], started_at=transfer_date)
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_member__district_to_district__other_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_b", "ks_b", "ms_b")
    assert_suspended(person, teams_extra, ["cf"], started_at=event.date)
    assert_suspended(
        person,
        teams_extra,
        ["mf_a", "kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, ["mf_b", "kf_b"], started_at=transfer_date)
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_member__district_to_region__same_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_a"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_suspended(person, teams_extra, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(
        person,
        teams_extra,
        ["mf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_member__district_to_region__other_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ms_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_extra, ["mf_a", "kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_b", "ks_b", None)
    assert_suspended(person, teams_extra, ["cf"], started_at=event.date)
    assert_suspended(
        person,
        teams_extra,
        ["mf_a", "kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, ["kf_b"], started_at=transfer_date)
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_member__region_to_district__same_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_suspended(person, teams_extra, ["kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_a"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_a", "ks_a", "ms_a")
    assert_suspended(person, teams_extra, ["kf_a", "cf"], started_at=event.date)
    assert_suspended(person, teams_extra, ["mf_a"], started_at=transfer_date)
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_member__region_to_district__other_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_suspended(person, teams_extra, ["kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_b", "ks_b", "ms_b")
    assert_suspended(person, teams_extra, ["cf"], started_at=event.date)
    assert_suspended(
        person,
        teams_extra,
        ["kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, ["mf_b", "kf_b"], started_at=transfer_date)
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_member__region_to_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=teams_extra["ks_a"])
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_extra, "ks_a", "ks_a", None)
    assert_suspended(person, teams_extra, ["kf_a", "cf"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_b", "ks_b", None)
    assert_suspended(person, teams_extra, ["cf"], started_at=event.date)
    assert_suspended(
        person,
        teams_extra,
        ["kf_a"],
        started_at=event.date,
        ended_at=transfer_date - relativedelta(days=1),
    )
    assert_suspended(person, teams_extra, ["kf_b"], started_at=transfer_date)
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_member__void_to_region(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=None)
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_extra, None, None, None)
    assert_suspended(person, teams_extra, ["cf"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ks_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ks_b", "ks_b", None)
    assert_suspended(person, teams_extra, ["cf"], started_at=event.date)
    assert_suspended(person, teams_extra, ["kf_b"], started_at=transfer_date)
    assert_member(person, teams_extra, [])


def test_transfer_membership__suspended_member__void_to_district(
    person_factory, teams_extra, person_event_factory, date_gen
):
    person = person_factory(status=Person.Status.PERSON, home_team=None)
    event = person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.Event.SUSPENSION_BEGIN
    )
    assert_person_teams(person, teams_extra, None, None, None)
    assert_suspended(person, teams_extra, ["cf"], started_at=event.date)
    assert_member(person, teams_extra, [])

    transfer_date = event.date + relativedelta(days=7)
    transfer_membership(person, teams_extra["ms_b"], transfer_date)

    assert_person_teams(person, teams_extra, "ms_b", "ks_b", "ms_b")
    assert_suspended(person, teams_extra, ["cf"], started_at=event.date)
    assert_suspended(person, teams_extra, ["kf_b", "mf_b"], started_at=transfer_date)
    assert_member(person, teams_extra, [])
