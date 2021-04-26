import re

import pytest

pytestmark = pytest.mark.django_db

from ..utils import profile_photo_path


def test_profile_photo_path(person, mocker):
    instance = mocker.Mock(person=person)
    filename = "bar.png"
    path = profile_photo_path(instance, filename)
    pattern = r"profile/person_\d+\/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\.png"
    assert re.match(pattern, path)
