import pytest
from glom import glom

from people.models import Person
from profiles.models import Profile

from .. import types
from ..models import ApiToken
from .utils import get_global_id

pytestmark = [pytest.mark.django_db(), pytest.mark.urls("pj_api.urls")]


@pytest.fixture
def dummy_people(person_factory):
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
        "dead": person_factory(
            status=Person.Status.DEAD, username="zombie", is_active=False
        ),
    }


@pytest.mark.parametrize(
    "status",
    [
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_MEMBER,
        Person.Status.SUPPORTER,
        Person.Status.SUSPENDED_SUPPORTER,
    ],
)
def test_person__public_by_status(api_call, person_factory, status):
    person = person_factory(status=status)
    id = get_global_id(types.PersonType, person.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            person (id: $id) {
                status
                username
                isVerified
                officialName
                degreeBeforeName
                officialFirstName
                officialLastName
                degreeAfterName
                displayName
                displayFirstName
                displayLastName
                email
                keycloakId
                profilePhoto
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.person") == {
        "status": person.status,
        "username": person.username,
        "isVerified": person.is_verified,
        "officialName": person.official_name,
        "degreeBeforeName": person.degree_before_name,
        "officialFirstName": person.official_first_name,
        "officialLastName": person.official_last_name,
        "degreeAfterName": person.degree_after_name,
        "displayName": person.display_name,
        "displayFirstName": person.display_first_name,
        "displayLastName": person.display_last_name,
        "email": None,
        "keycloakId": person.keycloak_id,
        "profilePhoto": None,
    }


def test_person__restricted_by_status(api_call, person_factory):
    person = person_factory(status=Person.Status.PERSON)
    id = get_global_id(types.PersonType, person.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            person (id: $id) {
                status
                username
                isVerified
                officialName
                degreeBeforeName
                officialFirstName
                officialLastName
                degreeAfterName
                displayName
                displayFirstName
                displayLastName
                email
                keycloakId
                profilePhoto
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.person") == {
        "status": person.status,
        "username": person.username,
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
        "keycloakId": person.keycloak_id,
        "profilePhoto": None,
    }


def test_person__not_active(api_call, person_factory):
    person = person_factory(is_active=False)
    id = get_global_id(types.PersonType, person.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            person (id: $id) {
                status
                username
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.person") is None


def test_person__with_profile_photo(
    api_call, person_factory, profile_factory, image_file
):
    person = person_factory(status=Person.Status.MEMBER)
    profile = profile_factory(person=person, photo=image_file)
    id = get_global_id(types.PersonType, person.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            person (id: $id) {
                status
                username
                profilePhoto
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.person") == {
        "status": person.status,
        "username": person.username,
        "profilePhoto": profile.photo_url,
    }


def test_person__restricted_email(api_call, person_factory, api_token_factory):
    api_token = api_token_factory(scopes=[ApiToken.PERSON_EMAIL])
    headers = {"HTTP_AUTHORIZATION": f"Bearer {api_token.token}"}
    person = person_factory(status=Person.Status.MEMBER)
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
        "username": person.username,
        "email": person.contact_email,
    }


def test_all_people__active_only(api_call, dummy_people):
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
        Person.Status.PERSON,
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_MEMBER,
        Person.Status.SUPPORTER,
        Person.Status.SUSPENDED_SUPPORTER,
    }


def test_all_people__filter_by_username(api_call, dummy_people):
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


def test_all_people__filter_by_keycloak_id(api_call, dummy_people):
    response = api_call(
        """
        query data ($keycloakId: String) {
            allPeople (filters: {keycloakId: {exact: $keycloakId}}) {
                edges {
                    node {
                        status
                        username
                    }
                }
            }
        }
        """,
        variables={"keycloakId": dummy_people["member"].keycloak_id},
    )
    assert "errors" not in response
    assert glom(response, ("data.allPeople.edges", ["node"])) == [
        {"username": "sheep", "status": Person.Status.MEMBER}
    ]


def test_all_people__filter_by_status(api_call, dummy_people):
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


def test_all_people__filter_by_status_in(api_call, dummy_people):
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


def test_all_people__search(api_call, dummy_people):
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


def test_person__with_group_membeships(
    api_call, person_factory, group_factory, group_membership_factory
):
    p1 = person_factory(status=Person.Status.MEMBER)
    g1 = group_factory()
    g2 = group_factory()
    group_membership_factory(group=g1, person=p1, is_auto=True)
    group_membership_factory(group=g2, person=p1, is_auto=False)
    p2 = person_factory(status=Person.Status.MEMBER)
    g3 = group_factory()
    group_membership_factory(group=g3, person=p2, is_auto=True)
    id = get_global_id(types.PersonType, p1.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            person (id: $id) {
                groupMemberships {
                    isAuto
                    group {
                        name
                    }
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    memberships = glom(response, "data.person.groupMemberships")
    assert len(memberships) == 2
    assert {"isAuto": True, "group": {"name": g1.name}} in memberships
    assert {"isAuto": False, "group": {"name": g2.name}} in memberships


def test_person__with_profiles(api_call, person_factory, profile_factory):
    p1 = person_factory(status=Person.Status.MEMBER)
    p2 = person_factory(status=Person.Status.MEMBER)
    pr1 = profile_factory(person=p1, kind=Profile.Kind.PIRATE)
    pr2 = profile_factory(person=p2, kind=Profile.Kind.PIRATE)
    pr3 = profile_factory(person=p1, kind=Profile.Kind.POLITICAL)
    pr3.soft_delete()
    pr4 = profile_factory(person=p1, kind=Profile.Kind.POLITICAL)
    id = get_global_id(types.PersonType, p1.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            person (id: $id) {
                id
                profiles {
                    email
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    profiles = glom(response, "data.person.profiles")
    assert len(profiles) == 2
    assert {"email": pr1.email} in profiles
    assert {"email": pr4.email} in profiles
