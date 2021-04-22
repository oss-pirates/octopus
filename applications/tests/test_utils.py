import re

import pytest

pytestmark = pytest.mark.django_db

from ..utils import application_scan_path, generate_secret_key


def test_generate_secret_key():
    secret_key = generate_secret_key()
    assert 999 < secret_key < 10000
    secret_key2 = generate_secret_key()
    assert secret_key != secret_key2


def test_application_scan_path(person, mocker):
    instance = mocker.Mock(person=person)
    filename = "foo.jpg"
    path = application_scan_path(instance, filename)
    pattern = r"application_scan/person_\d+\/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\.jpg"
    assert re.match(pattern, path)
