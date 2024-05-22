import re

import pytest

pytestmark = pytest.mark.django_db


def test_soft_delete(profile_factory, image_file):
    profile = profile_factory(photo=image_file)
    profile.soft_delete()
    assert profile.is_deleted
    assert profile.email is None
    assert profile.phone is None
    assert profile.facebook_url is None
    assert profile.twitter_url is None
    assert profile.instagram_url is None
    assert profile.text_short is None
    assert profile.text_long is None
    assert profile.photo.name is None


def test_directory_url(settings, profile):
    settings.DIRECTORY_URL = "https://dir.pirates"
    assert profile.directory_url == f"https://dir.pirates/profil/{profile.id}/"


def test_photo_url(settings, profile_factory, image_file):
    settings.DIRECTORY_URL = "https://dir.pirates"
    profile = profile_factory(photo=image_file)
    assert re.match(
        r"https://dir\.pirates/media/profile/person_\d+/[a-zA-Z0-9-]+\.png",
        profile.photo_url,
    )
