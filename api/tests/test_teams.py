from datetime import date

import pytest
from faker import Faker
from glom import glom

from organization.models import Team, TeamMembership

from .. import types
from .utils import get_global_id

pytestmark = [pytest.mark.django_db(), pytest.mark.urls("pj_api.urls")]

fake = Faker()


@pytest.fixture
def dummy_teams(team_factory):
    t1 = team_factory(
        parent=None,
        type=Team.Type.TEAM,
        level=Team.Level.ROOT,
        name="Main",
        shortcut="MAIN",
        is_terminated=False,
        established=fake.past_date(),
        jurisdiction=fake.sentence(),
        zulip_id=fake.pyint(),
        zulip_internal_url=fake.url(),
        forum_url=fake.url(),
        web_url=fake.url(),
        calendar_url=fake.url(),
        calendar_ical_url=fake.url(),
        contact_email=fake.ascii_email(),
        nextcloud_url=fake.url(),
    )
    t2 = team_factory(
        parent=t1,
        type=Team.Type.TEAM,
        level=Team.Level.ROOT,
        name="First",
        shortcut="FRST",
        is_terminated=False,
        established=fake.past_date(),
        jurisdiction=fake.sentence(),
        zulip_id=fake.pyint(),
        zulip_internal_url=fake.url(),
        forum_url=fake.url(),
        web_url=fake.url(),
        calendar_url=fake.url(),
        calendar_ical_url=fake.url(),
        contact_email=fake.ascii_email(),
        nextcloud_url=fake.url(),
    )
    t3 = team_factory(
        parent=t1,
        type=Team.Type.TEAM,
        level=Team.Level.ROOT,
        name="Term",
        shortcut="TER",
        is_terminated=True,
        established=fake.past_date(),
        jurisdiction=fake.sentence(),
        zulip_id=fake.pyint(),
        zulip_internal_url=fake.url(),
        forum_url=fake.url(),
        web_url=fake.url(),
        calendar_url=fake.url(),
        calendar_ical_url=fake.url(),
        contact_email=fake.ascii_email(),
        nextcloud_url=fake.url(),
    )
    return (t1, t2, t3)


@pytest.fixture
def dummy_memberships(dummy_teams, person_factory, team_membership_factory):
    team = dummy_teams[0]
    p1 = person_factory(username="Deadpool")
    p2 = person_factory(username="Wolverine")
    p3 = person_factory(username="Magneto")
    p4 = person_factory(username="Hulk")
    tm1 = team_membership_factory(team=team, person=p1, role=TeamMembership.Role.HEAD)
    tm2 = team_membership_factory(
        team=team,
        person=p2,
        started_at=date(2000, 1, 5),
        expected_end_at=date(2030, 4, 15),
    )
    tm3 = team_membership_factory(team=team, person=p3, ended_at=date(2005, 5, 25))
    tm4 = team_membership_factory(team=team, person=p4, is_suspended=True)
    return (tm1, tm2, tm3, tm4)


def test_team(api_call, dummy_teams):
    team = dummy_teams[0]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                parent {
                    name
                }
                type
                level
                name
                shortcut
                isTerminated
                established
                jurisdiction
                zulipUrl
                zulipInternalUrl
                forumUrl
                webUrl
                calendarUrl
                calendarIcalUrl
                contactEmail
                nextcloudUrl
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.team") == {
        "parent": team.parent,
        "type": team.type,
        "level": team.level,
        "name": team.name,
        "shortcut": team.shortcut,
        "isTerminated": team.is_terminated,
        "established": team.established.isoformat(),
        "jurisdiction": team.jurisdiction,
        "zulipUrl": team.zulip_url,
        "zulipInternalUrl": team.zulip_internal_url,
        "forumUrl": team.forum_url,
        "webUrl": team.web_url,
        "calendarUrl": team.calendar_url,
        "calendarIcalUrl": team.calendar_ical_url,
        "contactEmail": team.contact_email,
        "nextcloudUrl": team.nextcloud_url,
    }


def test_team__with_parent(api_call, dummy_teams):
    parent = dummy_teams[0]
    team = dummy_teams[1]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                parent {
                    name
                }
                name
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.team.name") == team.name
    assert glom(response, "data.team.parent") == {
        "name": parent.name,
    }


def test_team__children(api_call, dummy_teams):
    team = dummy_teams[0]
    child = dummy_teams[1]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                name
                children {
                    name
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.team.name") == team.name
    assert glom(response, "data.team.children") == [{"name": child.name}]


def test_team__children__filter_include_terminated(api_call, dummy_teams):
    team = dummy_teams[0]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                name
                children (filters: {includeTerminated: true}) {
                    name
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.team.name") == team.name
    assert set(glom(response, ("data.team.children", ["name"]))) == {
        "First",
        "Term",
    }


def test_team__children__filter_is_terminated__false(api_call, dummy_teams):
    team = dummy_teams[0]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                name
                children (filters: {includeTerminated: true, isTerminated: false}) {
                    name
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.team.name") == team.name
    assert set(glom(response, ("data.team.children", ["name"]))) == {
        "First",
    }


def test_team__children__filter_is_terminated__true(api_call, dummy_teams):
    team = dummy_teams[0]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                name
                children (filters: {includeTerminated: true, isTerminated: true}) {
                    name
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.team.name") == team.name
    assert set(glom(response, ("data.team.children", ["name"]))) == {
        "Term",
    }


def test_team__children__filter_is_terminated__no_include(api_call, dummy_teams):
    team = dummy_teams[0]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                name
                children (filters: {isTerminated: true}) {
                    name
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.team.name") == team.name
    assert not glom(response, ("data.team.children", ["name"]))


def test_all_teams(api_call, dummy_teams):
    response = api_call(
        """
        query {
            allTeams {
                edges {
                    node {
                        id
                        name
                    }
                }
            }
        }
        """
    )
    assert "errors" not in response
    assert set(glom(response, ("data.allTeams.edges", ["node.name"]))) == {
        "Main",
        "First",
    }


def test_all_teams__filter_include_terminated(api_call, dummy_teams):
    response = api_call(
        """
        query {
            allTeams (filters: {includeTerminated: true}) {
                edges {
                    node {
                        id
                        name
                    }
                }
            }
        }
        """
    )
    assert "errors" not in response
    assert set(glom(response, ("data.allTeams.edges", ["node.name"]))) == {
        "Main",
        "First",
        "Term",
    }


def test_all_teams__filter_is_terminated__false(api_call, dummy_teams):
    response = api_call(
        """
        query {
            allTeams (filters: {includeTerminated: true, isTerminated: false}) {
                edges {
                    node {
                        id
                        name
                    }
                }
            }
        }
        """
    )
    assert "errors" not in response
    assert set(glom(response, ("data.allTeams.edges", ["node.name"]))) == {
        "Main",
        "First",
    }


def test_all_teams__filter_is_terminated__true(api_call, dummy_teams):
    response = api_call(
        """
        query {
            allTeams (filters: {includeTerminated: true, isTerminated: true}) {
                edges {
                    node {
                        id
                        name
                    }
                }
            }
        }
        """
    )
    assert "errors" not in response
    assert set(glom(response, ("data.allTeams.edges", ["node.name"]))) == {
        "Term",
    }


def test_all_teams__filter_is_terminated__no_include(api_call, dummy_teams):
    response = api_call(
        """
        query {
            allTeams (filters: {isTerminated: true}) {
                edges {
                    node {
                        id
                        name
                    }
                }
            }
        }
        """
    )
    assert "errors" not in response
    assert not glom(response, ("data.allTeams.edges", ["node.name"]))


@pytest.mark.freeze_time("2020-06-01")
def test_team__with_memberships(api_call, dummy_teams, dummy_memberships):
    team = dummy_teams[0]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                memberships {
                    person {
                        username
                    }
                    role
                    isActive
                    isSuspended
                    startedAt
                    endedAt
                    expectedEndAt
                    roleOrder
                    roleDisplay
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    memberships = glom(response, "data.team.memberships")
    assert len(memberships) == 3
    print(memberships)
    assert {
        "person": {"username": "Deadpool"},
        "role": TeamMembership.Role.HEAD,
        "isActive": True,
        "isSuspended": False,
        "startedAt": None,
        "endedAt": None,
        "expectedEndAt": None,
        "roleOrder": 2,
        "roleDisplay": "vedoucí",
    } in memberships
    assert {
        "person": {"username": "Wolverine"},
        "role": TeamMembership.Role.MEMBER,
        "isActive": True,
        "isSuspended": False,
        "startedAt": "2000-01-05",
        "endedAt": None,
        "expectedEndAt": "2030-04-15",
        "roleOrder": 0,
        "roleDisplay": "člen/ka",
    } in memberships
    assert {
        "person": {"username": "Hulk"},
        "role": TeamMembership.Role.MEMBER,
        "isActive": True,
        "isSuspended": True,
        "startedAt": None,
        "endedAt": None,
        "expectedEndAt": None,
        "roleOrder": 0,
        "roleDisplay": "člen/ka",
    } in memberships


@pytest.mark.freeze_time("2020-06-01")
def test_team__with_memberships__include_inactive(
    api_call, dummy_teams, dummy_memberships
):
    team = dummy_teams[0]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                memberships (filters: {includeInactive: true}) {
                    person {
                        username
                    }
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert set(glom(response, ("data.team.memberships", ["person.username"]))) == {
        "Deadpool",
        "Wolverine",
        "Magneto",
        "Hulk",
    }


@pytest.mark.freeze_time("2020-06-01")
def test_team__with_memberships__is_active__true(
    api_call, dummy_teams, dummy_memberships
):
    team = dummy_teams[0]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                memberships (filters: {includeInactive: true, isActive: true}) {
                    person {
                        username
                    }
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert set(glom(response, ("data.team.memberships", ["person.username"]))) == {
        "Deadpool",
        "Wolverine",
        "Hulk",
    }


@pytest.mark.freeze_time("2020-06-01")
def test_team__with_memberships__is_active__false(
    api_call, dummy_teams, dummy_memberships
):
    team = dummy_teams[0]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                memberships (filters: {includeInactive: true, isActive: false}) {
                    person {
                        username
                    }
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert set(glom(response, ("data.team.memberships", ["person.username"]))) == {
        "Magneto",
    }


@pytest.mark.freeze_time("2020-06-01")
def test_team__with_memberships__is_active__no_include(
    api_call, dummy_teams, dummy_memberships
):
    team = dummy_teams[0]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                memberships (filters: {isActive: false}) {
                    person {
                        username
                    }
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert not glom(response, ("data.team.memberships", ["person.username"]))


@pytest.mark.freeze_time("2020-06-01")
def test_team__with_memberships__is_suspended__true(
    api_call, dummy_teams, dummy_memberships
):
    team = dummy_teams[0]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                memberships (filters: {isSuspended: true}) {
                    person {
                        username
                    }
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert set(glom(response, ("data.team.memberships", ["person.username"]))) == {
        "Hulk",
    }


@pytest.mark.freeze_time("2020-06-01")
def test_team__with_memberships__is_suspended__false(
    api_call, dummy_teams, dummy_memberships
):
    team = dummy_teams[0]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                memberships (filters: {isSuspended: false}) {
                    person {
                        username
                    }
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert set(glom(response, ("data.team.memberships", ["person.username"]))) == {
        "Deadpool",
        "Wolverine",
    }


@pytest.mark.freeze_time("2020-06-01")
def test_team__with_memberships__active_at(api_call, dummy_teams, dummy_memberships):
    team = dummy_teams[0]
    id = get_global_id(types.TeamType, team.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            team (id: $id) {
                memberships (filters: {includeInactive: true, activeAt: "1999-01-01"}) {
                    person {
                        username
                    }
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert set(glom(response, ("data.team.memberships", ["person.username"]))) == {
        "Deadpool",
        "Magneto",
        "Hulk",
    }
