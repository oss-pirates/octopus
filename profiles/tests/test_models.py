import tempfile

import pytest
from django.core.files.images import ImageFile

pytestmark = pytest.mark.django_db


@pytest.fixture
def image_file():
    with tempfile.NamedTemporaryFile(suffix=".png") as file:
        yield ImageFile(file, name=file.name)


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
