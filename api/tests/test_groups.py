import pytest
from faker import Faker
from glom import glom

from organization.models import Group

from .. import types
from .utils import get_global_id

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.urls("pj_api.urls")]

fake = Faker()


@pytest.fixture
def dummy_groups(group_factory):
    group_factory(
        name="Raspberries",
        shortcut="rasp",
        voting=False,
        management=Group.Management.AUTO,
    )
    group_factory(
        name="Blueberries",
        shortcut="blue",
        voting=True,
        management=Group.Management.AUTO,
    )
    group_factory(
        name="Bluegrass",
        shortcut="grass",
        voting=True,
        management=Group.Management.MANUAL,
    )


def test_group(api_call, group):
    id = get_global_id(types.GroupType, group.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            group (id: $id) {
                name
                shortcut
                management
                voting
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.group") == {
        "name": group.name,
        "shortcut": group.shortcut,
        "management": group.management,
        "voting": group.voting,
    }


def test_group__with_memberships(
    api_call, group, group_membership_factory, person_factory
):
    p1 = person_factory()
    p2 = person_factory()
    group_membership_factory(group=group, person=p1, is_auto=True)
    group_membership_factory(group=group, person=p2, is_auto=False)
    id = get_global_id(types.GroupType, group.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            group (id: $id) {
                memberships {
                    isAuto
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
    memberships = glom(response, "data.group.memberships")
    assert len(memberships) == 2
    assert {"isAuto": True, "person": {"username": p1.username}} in memberships
    assert {"isAuto": False, "person": {"username": p2.username}} in memberships


def test_all_groups(api_call, dummy_groups):
    response = api_call(
        """
        query {
            allGroups {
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
    assert set(glom(response, ("data.allGroups.edges", ["node.name"]))) == {
        "Raspberries",
        "Blueberries",
        "Bluegrass",
    }


def test_all_groups__filter_by_voting(api_call, dummy_groups):
    response = api_call(
        """
        query {
            allGroups (filters: {voting: true}) {
                edges {
                    node {
                        name
                    }
                }
            }
        }
        """
    )
    assert "errors" not in response
    assert set(glom(response, ("data.allGroups.edges", ["node.name"]))) == {
        "Blueberries",
        "Bluegrass",
    }


def test_all_groups__filter_by_management(api_call, dummy_groups):
    response = api_call(
        """
        query data ($management: Management) {
            allGroups (filters: {management: $management}) {
                edges {
                    node {
                        name
                        management
                    }
                }
            }
        }
        """,
        variables={"management": "MANUAL"},
    )
    assert "errors" not in response
    assert glom(response, ("data.allGroups.edges", ["node"])) == [
        {"name": "Bluegrass", "management": Group.Management.MANUAL}
    ]


def test_all_groups__filter_by_shortcut(api_call, dummy_groups):
    response = api_call(
        """
        query data ($shortcut: String) {
            allGroups (filters: {shortcut: {exact: $shortcut}}) {
                edges {
                    node {
                        name
                    }
                }
            }
        }
        """,
        variables={"shortcut": "rasp"},
    )
    assert "errors" not in response
    assert glom(response, ("data.allGroups.edges", ["node.name"])) == ["Raspberries"]


def test_all_groups__filter_by_name(api_call, dummy_groups):
    response = api_call(
        """
        query data ($name: String) {
            allGroups (filters: {name: {contains: $name}}) {
                edges {
                    node {
                        name
                    }
                }
            }
        }
        """,
        variables={"name": "berrie"},
    )
    assert "errors" not in response
    assert set(glom(response, ("data.allGroups.edges", ["node.name"]))) == {
        "Raspberries",
        "Blueberries",
    }
