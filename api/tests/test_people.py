import pytest
from glom import glom

from people.models import Person

from .. import types
from ..models import ApiToken
from .utils import get_global_id

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.urls("pj_api.urls")]


@pytest.fixture
def people(person_factory):
    return {
        "person": person_factory(status=Person.Status.PERSON, username="horse"),
        "supporter": person_factory(status=Person.Status.SUPPORTER, username="pig"),
        "member": person_factory(status=Person.Status.MEMBER, username="sheep"),
        "suspended_member": person_factory(
            status=Person.Status.SUSPENDED_MEMBER, username="cat"
        ),
        "suspended_supporter": person_factory(
            status=Person.Status.SUSPENDED_SUPPORTER, username="dog"
        ),
        "dead": person_factory(status=Person.Status.DEAD, username="zombie"),
    }


def test_person(api_call, person_factory):
    person = person_factory(
        status=Person.Status.MEMBER,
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
    id = get_global_id(types.PersonType, person.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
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
    assert "errors" not in response
    assert glom(response, "data.person") == {
        "status": Person.Status.MEMBER,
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


def test_person__restricted_fields(api_call, person_factory, api_token_factory):
    api_token = api_token_factory(scopes=[ApiToken.PERSON_EMAIL])
    headers = {"HTTP_AUTHORIZATION": f"Bearer {api_token.token}"}
    person = person_factory(
        status=Person.Status.MEMBER, username="bat", contact_email="secret@mail.cz"
    )
    id = get_global_id(types.PersonType, person.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            person (id: $id) {
                username
                email
            }
        }
        """,
        variables={"id": id},
        headers=headers,
    )
    assert "errors" not in response
    assert glom(response, "data.person") == {
        "username": "bat",
        "email": "secret@mail.cz",
    }


def test_all_people__visible_in_directory_only(api_call, people):
    response = api_call(
        """
        query {
            allPeople {
                edges {
                    node {
                        id
                        status
                    }
                }
            }
        }
        """
    )
    assert "errors" not in response
    assert set(glom(response, ("data.allPeople.edges", ["node.status"]))) == {
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_MEMBER,
        Person.Status.SUPPORTER,
        Person.Status.SUSPENDED_SUPPORTER,
    }


def test_all_people__filter_by_username(api_call, people):
    response = api_call(
        """
        query data ($username: String) {
            allPeople (filters: {username: {exact: $username}}) {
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
    assert "errors" not in response
    assert glom(response, ("data.allPeople.edges", ["node"])) == [
        {"username": "sheep", "status": Person.Status.MEMBER}
    ]


def test_all_people__filter_by_status(api_call, people):
    response = api_call(
        """
        query data ($status: Status) {
            allPeople (filters: {status: $status}) {
                edges {
                    node {
                        status
                        username
                    }
                }
            }
        }
        """,
        variables={"status": "SUSPENDED_MEMBER"},
    )
    assert "errors" not in response
    assert glom(response, ("data.allPeople.edges", ["node"])) == [
        {"username": "cat", "status": Person.Status.SUSPENDED_MEMBER}
    ]


def test_all_people__filter_by_status_in(api_call, people):
    response = api_call(
        """
        query data ($status: [Status!]) {
            allPeople (filters: {statusIn: $status}) {
                edges {
                    node {
                        status
                        username
                    }
                }
            }
        }
        """,
        variables={"status": ["SUSPENDED_MEMBER", "MEMBER"]},
    )
    assert "errors" not in response
    nodes = glom(response, ("data.allPeople.edges", ["node"]))
    assert len(nodes) == 2
    assert {"username": "cat", "status": Person.Status.SUSPENDED_MEMBER} in nodes
    assert {"username": "sheep", "status": Person.Status.MEMBER} in nodes


def test_all_people__search(api_call, people):
    response = api_call(
        """
        query data ($search: String) {
            allPeople (filters: {search: $search}) {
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
    assert "errors" not in response
    assert {"username": "sheep", "status": Person.Status.MEMBER} in glom(
        response, ("data.allPeople.edges", ["node"])
    )
