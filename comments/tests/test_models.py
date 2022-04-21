import pytest
from django.contrib.auth.models import Group as AuthGroup

pytestmark = pytest.mark.django_db


def test_comment__save_role(user, person, comment_factory):
    group = AuthGroup.objects.first()
    user.set_active_group(group)
    comment = comment_factory(author=user, content_object=person)
    comment.refresh_from_db()
    assert comment.as_role == group.name
