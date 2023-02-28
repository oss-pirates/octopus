import pytest
from faker import Faker
from glom import glom

from organization.models import Group
from people.models import Person

from .. import types
from ..models import ApiToken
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
        forum_id=123,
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
                rejmanCode
                forumId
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
        "rejmanCode": None,
        "forumId": group.forum_id,
    }


def test_group__restricted_rejman_code(api_call, group, api_token_factory):
    api_token = api_token_factory(scopes=[ApiToken.GROUP_REJMAN_CODE])
    headers = {"HTTP_AUTHORIZATION": f"Bearer {api_token.token}"}
    id = get_global_id(types.GroupType, group.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            group (id: $id) {
                name
                rejmanCode
            }
        }
        """,
        variables={"id": id},
        headers=headers,
    )
    assert "errors" not in response
    assert glom(response, "data.group") == {
        "name": group.name,
        "rejmanCode": group.rejman_code,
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


def test_group__with_memberships__not_public_person(
    api_call, group, group_membership_factory, person_factory
):
    p1 = person_factory(status=Person.Status.MEMBER)
    p2 = person_factory(status=Person.Status.PERSON)
    group_membership_factory(group=group, person=p1)
    group_membership_factory(group=group, person=p2)
    id = get_global_id(types.GroupType, group.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            group (id: $id) {
                memberships {
                    person {
                        status
                        username
                        isVerified
                        username
                        officialName
                        degreeBeforeName
                        officialFirstName
                        officialLastName
                        degreeAfterName
                        displayName
                        displayFirstName
                        displayLastName
                        email
                    }
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    people = glom(response, ("data.group.memberships", ["person"]))
    assert len(people) == 2
    assert {
        "status": p1.status,
        "username": p1.username,
        "isVerified": p1.is_verified,
        "officialName": p1.official_name,
        "degreeBeforeName": p1.degree_before_name,
        "officialFirstName": p1.official_first_name,
        "officialLastName": p1.official_last_name,
        "degreeAfterName": p1.degree_after_name,
        "displayName": p1.display_name,
        "displayFirstName": p1.display_first_name,
        "displayLastName": p1.display_last_name,
        "email": None,
    } in people
    assert {
        "status": p2.status,
        "username": p2.username,
        "isVerified": None,
        "officialName": None,
        "degreeBeforeName": None,
        "officialFirstName": None,
        "officialLastName": None,
        "degreeAfterName": None,
        "displayName": None,
        "displayFirstName": None,
        "displayLastName": None,
        "email": None,
    } in people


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
