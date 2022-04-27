import json

import pytest
from glom import glom
from graphene.relay import Node

from people.models import Person

from .. import types
from ..models import ApiToken

pytestmark = pytest.mark.django_db


@pytest.fixture
def people(person_factory):
    return {
        "person": person_factory(status=Person.PERSON, username="horse"),
        "supporter": person_factory(status=Person.SUPPORTER, username="pig"),
        "member": person_factory(status=Person.MEMBER, username="sheep"),
        "suspended_member": person_factory(
            status=Person.SUSPENDED_MEMBER, username="cat"
        ),
        "suspended_supporter": person_factory(
            status=Person.SUSPENDED_SUPPORTER, username="dog"
        ),
        "dead": person_factory(status=Person.DEAD, username="zombie"),
    }


def test_person(client_query, person_factory):
    person = person_factory(
        status=Person.MEMBER,
        username="fish",
        is_verified=True,
        degree_before_name="Mgr.",
        official_first_name="Kapr",
        official_last_name="Obecný",
        degree_after_name="DPH",
        display_first_name="Kapřík",
        display_last_name="Obecník",
        is_display_name_approved=True,
        contact_email="secret@mail.cz",
    )
    id = Node.to_global_id(types.PersonNode, person.id)
    response = client_query(
        """
        query ($id: ID) {
            person (id: $id) {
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
        """,
        variables={"id": id},
    )
    content = json.loads(response.content)
    assert "errors" not in content
    assert glom(content, "data.person") == {
        "status": "MEMBER",
        "username": "fish",
        "isVerified": True,
        "officialName": "Mgr. Kapr Obecný DPH",
        "degreeBeforeName": "Mgr.",
        "officialFirstName": "Kapr",
        "officialLastName": "Obecný",
        "degreeAfterName": "DPH",
        "displayName": "Kapřík Obecník",
        "displayFirstName": "Kapřík",
        "displayLastName": "Obecník",
        "email": None,
    }


def test_person__restricted_fields(client_query, person_factory, api_token_factory):
    api_token = api_token_factory(scopes=[ApiToken.PERSON_EMAIL])
    headers = {"HTTP_AUTHORIZATION": f"Bearer {api_token.token}"}
    person = person_factory(
        status=Person.MEMBER, username="bat", contact_email="secret@mail.cz"
    )
    id = Node.to_global_id(types.PersonNode, person.id)
    response = client_query(
        """
        query ($id: ID) {
            person (id: $id) {
                username
                email
            }
        }
        """,
        variables={"id": id},
        headers=headers,
    )
    content = json.loads(response.content)
    assert "errors" not in content
    assert glom(content, "data.person") == {
        "username": "bat",
        "email": "secret@mail.cz",
    }


def test_all_people__visible_in_directory_only(client_query, people):
    response = client_query(
        """
        query {
            allPeople {
                edges {
                    node {
                        status
                    }
                }
            }
        }
        """
    )
    content = json.loads(response.content)
    assert "errors" not in content
    assert set(glom(content, ("data.allPeople.edges", ["node.status"]))) == {
        "MEMBER",
        "SUSPENDED_MEMBER",
        "SUPPORTER",
        "SUSPENDED_SUPPORTER",
    }


def test_all_people__filter_by_username(client_query, people):
    response = client_query(
        """
        query data ($username: String) {
            allPeople (username: $username) {
                edges {
                    node {
                        status
                        username
                    }
                }
            }
        }
        """,
        variables={"username": "sheep"},
    )
    content = json.loads(response.content)
    assert "errors" not in content
    assert glom(content, ("data.allPeople.edges", ["node"])) == [
        {"username": "sheep", "status": "MEMBER"}
    ]


def test_all_people__filter_by_status(client_query, people):
    response = client_query(
        """
        query data ($status: String) {
            allPeople (status: $status) {
                edges {
                    node {
                        status
                        username
                    }
                }
            }
        }
        """,
        variables={"status": "suspended_member"},
    )
    content = json.loads(response.content)
    assert "errors" not in content
    assert glom(content, ("data.allPeople.edges", ["node"])) == [
        {"username": "cat", "status": "SUSPENDED_MEMBER"}
    ]


def test_all_people__search(client_query, people):
    response = client_query(
        """
        query data ($search: String) {
            allPeople (search: $search) {
                edges {
                    node {
                        status
                        username
                    }
                }
            }
        }
        """,
        variables={"search": "heep"},
    )
    content = json.loads(response.content)
    assert "errors" not in content
    assert {"username": "sheep", "status": "MEMBER"} in glom(
        content, ("data.allPeople.edges", ["node"])
    )
