import pytest

from organization.models import TeamMembership
from people.models import Person, PersonEvent

from ..automation import transfer_membership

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
    team_membership_factory(person=person, team=teams_set["some_team"])
    transfer_membership(person, teams_set["ms_b"])
    assert TeamMembership.objects.filter(
        person=person,
        team=teams_set["some_team"],
        role=TeamMembership.MEMBER,
        is_suspended=False,
    ).exists()


# jen namátkovej test pro jistotu, ošetřuje to Person.save()
@pytest.mark.parametrize("team_id", ["mf_b", "kf_b", "some_team", "pks_a"])
def test_transfer_membership__wrong_team_type(person_factory, teams_set, team_id):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    with pytest.raises(ValueError):
        transfer_membership(person, teams_set[team_id])


def test_transfer_membership__person(person_factory, teams_set):
    person = person_factory(status=Person.PERSON, home_team=teams_set["ms_a"])
    assert person.region == teams_set["ks_a"]
    assert person.district == teams_set["ms_a"]
    transfer_membership(person, teams_set["ms_b"])
    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.home_team == teams_set["ms_b"]
    assert person.region == teams_set["ks_b"]
    assert person.district == teams_set["ms_b"]


@pytest.mark.parametrize(
    "old_setup, new_setup",
    [
        # home_team, region, district, [memberships]
        (
            ("ms_a", "ks_a", "ms_a", ["regp_ms_a", "regp_ks_a", "regp"]),
            ("ms_b", "ks_b", "ms_b", ["regp_ms_b", "regp_ks_b", "regp"]),
        ),
        (
            ("ms_a", "ks_a", "ms_a", ["regp_ms_a", "regp_ks_a", "regp"]),
            ("ks_a", "ks_a", None, ["regp_ks_a", "regp"]),
        ),
        (
            ("ms_a", "ks_a", "ms_a", ["regp_ms_a", "regp_ks_a", "regp"]),
            ("ks_b", "ks_b", None, ["regp_ks_b", "regp"]),
        ),
        (
            ("ks_a", "ks_a", None, ["regp_ks_a", "regp"]),
            ("ms_a", "ks_a", "ms_a", ["regp_ms_a", "regp_ks_a", "regp"]),
        ),
        (
            ("ks_a", "ks_a", None, ["regp_ks_a", "regp"]),
            ("ks_b", "ks_b", None, ["regp_ks_b", "regp"]),
        ),
        (
            ("ks_a", "ks_a", None, ["regp_ks_a", "regp"]),
            ("ms_b", "ks_b", "ms_b", ["regp_ms_b", "regp_ks_b", "regp"]),
        ),
    ],
)
def test_transfer_membership__supporter(
    person_factory, teams_set, person_event_factory, old_setup, new_setup
):
    old_home, old_region, old_district, old_teams = old_setup
    new_home, new_region, new_district, new_teams = new_setup
    person = person_factory(status=Person.PERSON, home_team=teams_set[old_home])
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)

    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.region == teams_set[old_region]
    assert person.district == (teams_set[old_district] if old_district else None)
    assert_member(person, teams_set, old_teams)
    assert_suspended(person, teams_set, [])

    transfer_membership(person, teams_set[new_home])

    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.home_team == teams_set[new_home]
    assert person.region == teams_set[new_region]
    assert person.district == (teams_set[new_district] if new_district else None)
    assert_member(person, teams_set, new_teams)
    assert_suspended(person, teams_set, [])


@pytest.mark.parametrize(
    "old_setup, new_setup",
    [
        # home_team, region, district, [memberships]
        (
            ("ms_a", "ks_a", "ms_a", ["regp_ms_a", "regp_ks_a", "regp"]),
            ("ms_b", "ks_b", "ms_b", ["regp_ms_b", "regp_ks_b", "regp"]),
        ),
        (
            ("ms_a", "ks_a", "ms_a", ["regp_ms_a", "regp_ks_a", "regp"]),
            ("ks_a", "ks_a", None, ["regp_ks_a", "regp"]),
        ),
        (
            ("ms_a", "ks_a", "ms_a", ["regp_ms_a", "regp_ks_a", "regp"]),
            ("ks_b", "ks_b", None, ["regp_ks_b", "regp"]),
        ),
        (
            ("ks_a", "ks_a", None, ["regp_ks_a", "regp"]),
            ("ms_a", "ks_a", "ms_a", ["regp_ms_a", "regp_ks_a", "regp"]),
        ),
        (
            ("ks_a", "ks_a", None, ["regp_ks_a", "regp"]),
            ("ks_b", "ks_b", None, ["regp_ks_b", "regp"]),
        ),
        (
            ("ks_a", "ks_a", None, ["regp_ks_a", "regp"]),
            ("ms_b", "ks_b", "ms_b", ["regp_ms_b", "regp_ks_b", "regp"]),
        ),
    ],
)
def test_transfer_membership__suspended_supporter(
    person_factory, teams_set, person_event_factory, old_setup, new_setup, date_gen
):
    old_home, old_region, old_district, old_teams = old_setup
    new_home, new_region, new_district, new_teams = new_setup
    person = person_factory(status=Person.PERSON, home_team=teams_set[old_home])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN
    )

    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.region == teams_set[old_region]
    assert person.district == (teams_set[old_district] if old_district else None)
    assert_member(person, teams_set, [])
    assert_suspended(person, teams_set, old_teams)

    transfer_membership(person, teams_set[new_home])

    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.home_team == teams_set[new_home]
    assert person.region == teams_set[new_region]
    assert person.district == (teams_set[new_district] if new_district else None)
    assert_member(person, teams_set, [])
    assert_suspended(person, teams_set, new_teams)


@pytest.mark.parametrize(
    "old_setup, new_setup",
    [
        # home_team, region, district, [memberships]
        (
            ("ms_a", "ks_a", "ms_a", ["mf_a", "kf_a", "cf"]),
            ("ms_b", "ks_b", "ms_b", ["mf_b", "kf_b", "cf"]),
        ),
        (
            ("ms_a", "ks_a", "ms_a", ["mf_a", "kf_a", "cf"]),
            ("ks_a", "ks_a", None, ["kf_a", "cf"]),
        ),
        (
            ("ms_a", "ks_a", "ms_a", ["mf_a", "kf_a", "cf"]),
            ("ks_b", "ks_b", None, ["kf_b", "cf"]),
        ),
        (
            ("ks_a", "ks_a", None, ["kf_a", "cf"]),
            ("ms_a", "ks_a", "ms_a", ["mf_a", "kf_a", "cf"]),
        ),
        (
            ("ks_a", "ks_a", None, ["kf_a", "cf"]),
            ("ks_b", "ks_b", None, ["kf_b", "cf"]),
        ),
        (
            ("ks_a", "ks_a", None, ["kf_a", "cf"]),
            ("ms_b", "ks_b", "ms_b", ["mf_b", "kf_b", "cf"]),
        ),
    ],
)
def test_transfer_membership__member(
    person_factory, teams_set, person_event_factory, old_setup, new_setup
):
    old_home, old_region, old_district, old_teams = old_setup
    new_home, new_region, new_district, new_teams = new_setup
    person = person_factory(status=Person.PERSON, home_team=teams_set[old_home])
    person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)

    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.region == teams_set[old_region]
    assert person.district == (teams_set[old_district] if old_district else None)
    assert_member(person, teams_set, old_teams)
    assert_suspended(person, teams_set, [])

    transfer_membership(person, teams_set[new_home])

    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.home_team == teams_set[new_home]
    assert person.region == teams_set[new_region]
    assert person.district == (teams_set[new_district] if new_district else None)
    assert_member(person, teams_set, new_teams)
    assert_suspended(person, teams_set, [])


@pytest.mark.parametrize(
    "old_setup, new_setup",
    [
        # home_team, region, district, [memberships]
        (
            ("ms_a", "ks_a", "ms_a", ["mf_a", "kf_a", "cf"]),
            ("ms_b", "ks_b", "ms_b", ["mf_b", "kf_b", "cf"]),
        ),
        (
            ("ms_a", "ks_a", "ms_a", ["mf_a", "kf_a", "cf"]),
            ("ks_a", "ks_a", None, ["kf_a", "cf"]),
        ),
        (
            ("ms_a", "ks_a", "ms_a", ["mf_a", "kf_a", "cf"]),
            ("ks_b", "ks_b", None, ["kf_b", "cf"]),
        ),
        (
            ("ks_a", "ks_a", None, ["kf_a", "cf"]),
            ("ms_a", "ks_a", "ms_a", ["mf_a", "kf_a", "cf"]),
        ),
        (
            ("ks_a", "ks_a", None, ["kf_a", "cf"]),
            ("ks_b", "ks_b", None, ["kf_b", "cf"]),
        ),
        (
            ("ks_a", "ks_a", None, ["kf_a", "cf"]),
            ("ms_b", "ks_b", "ms_b", ["mf_b", "kf_b", "cf"]),
        ),
    ],
)
def test_transfer_membership__suspended_member(
    person_factory, teams_set, person_event_factory, old_setup, new_setup, date_gen
):
    old_home, old_region, old_district, old_teams = old_setup
    new_home, new_region, new_district, new_teams = new_setup
    person = person_factory(status=Person.PERSON, home_team=teams_set[old_home])
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUSPENSION_BEGIN
    )

    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.region == teams_set[old_region]
    assert person.district == (teams_set[old_district] if old_district else None)
    assert_member(person, teams_set, [])
    assert_suspended(person, teams_set, old_teams)

    transfer_membership(person, teams_set[new_home])

    person.refresh_from_db(fields=["home_team", "region", "district"])
    assert person.home_team == teams_set[new_home]
    assert person.region == teams_set[new_region]
    assert person.district == (teams_set[new_district] if new_district else None)
    assert_member(person, teams_set, [])
    assert_suspended(person, teams_set, new_teams)
