import pytest

pytestmark = pytest.mark.django_db

from ..models import Profile


def test_profile__live(profile_factory):
    p1 = profile_factory(is_deleted=False)
    p2 = profile_factory(is_deleted=True)
    p3 = profile_factory(is_deleted=False)
    assert set(Profile.objects.live()) == {p1, p3}
