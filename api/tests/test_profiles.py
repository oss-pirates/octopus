import pytest
from glom import glom

from people.models import Person
from profiles.models import Profile

from .. import types
from .utils import get_global_id

pytestmark = [pytest.mark.django_db(), pytest.mark.urls("pj_api.urls")]


def test_profile(api_call, profile_factory, image_file):
    profile = profile_factory(photo=image_file)
    id = get_global_id(types.ProfileType, profile.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            profile (id: $id) {
                kind
                email
                phone
                webUrl
                facebookUrl
                twitterUrl
                instagramUrl
                youtubeUrl
                flickrUrl
                tiktokUrl
                mastodonUrl
                textShort
                textLong
                url
                photo
                calendarUrl
                calendarIcalUrl
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.profile") == {
        "kind": profile.kind,
        "email": profile.email,
        "phone": profile.phone,
        "webUrl": profile.web_url,
        "facebookUrl": profile.facebook_url,
        "twitterUrl": profile.twitter_url,
        "instagramUrl": profile.instagram_url,
        "youtubeUrl": profile.youtube_url,
        "flickrUrl": profile.flickr_url,
        "tiktokUrl": profile.tiktok_url,
        "mastodonUrl": profile.mastodon_url,
        "textShort": profile.text_short,
        "textLong": profile.text_long,
        "url": profile.directory_url,
        "photo": profile.photo_url,
        "calendarUrl": profile.calendar_url,
        "calendarIcalUrl": profile.calendar_ical_url,
    }


def test_profile__deleted(api_call, profile):
    id = get_global_id(types.ProfileType, profile.id)
    profile.soft_delete()
    response = api_call(
        """
        query ($id: GlobalID!) {
            profile (id: $id) {
                id
                kind
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.profile") is None


def test_profile__with_person(api_call, person_factory, profile_factory):
    person = person_factory(status=Person.Status.MEMBER)
    profile = profile_factory(person=person)
    id = get_global_id(types.ProfileType, profile.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            profile (id: $id) {
                id
                person {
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
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.profile.person") == {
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
    }


def test_profile__with_not_public_person(api_call, person_factory, profile_factory):
    person = person_factory(status=Person.Status.PERSON)
    profile = profile_factory(person=person)
    id = get_global_id(types.ProfileType, profile.id)
    response = api_call(
        """
        query ($id: GlobalID!) {
            profile (id: $id) {
                id
                person {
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
                }
            }
        }
        """,
        variables={"id": id},
    )
    assert "errors" not in response
    assert glom(response, "data.profile.person") == {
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
    }


def test_all_profiles(api_call, profile_factory):
    p1 = profile_factory()
    p2 = profile_factory()
    p3 = profile_factory()
    p2.soft_delete()
    response = api_call(
        """
        query {
            allProfiles {
                edges {
                    node {
                        email
                    }
                }
            }
        }
        """
    )
    assert "errors" not in response
    assert set(glom(response, ("data.allProfiles.edges", ["node.email"]))) == {
        p1.email,
        p3.email,
    }


def test_all_profiles__filter_by_kind(api_call, profile_factory):
    p1 = profile_factory(kind=Profile.Kind.PIRATE)
    p2 = profile_factory(kind=Profile.Kind.POLITICAL)
    p3 = profile_factory(kind=Profile.Kind.PIRATE)
    response = api_call(
        """
        query data ($kind: Kind) {
            allProfiles (filters: {kind: $kind}) {
                edges {
                    node {
                        email
                    }
                }
            }
        }
        """,
        variables={"kind": "PIRATE"},
    )
    assert "errors" not in response
    assert set(glom(response, ("data.allProfiles.edges", ["node.email"]))) == {
        p1.email,
        p3.email,
    }
