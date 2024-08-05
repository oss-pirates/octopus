import pytest
from faker import Faker
from glom import glom

from organization.models import Team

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
    )
    return [t1, t2, t3]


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
