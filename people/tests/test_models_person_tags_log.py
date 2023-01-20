import pytest
from django.contrib.auth.models import Group as AuthGroup
from django.contrib.contenttypes.models import ContentType

from ..models import PersonTagsLog, ProblemTag

pytestmark = pytest.mark.django_db


@pytest.fixture
def user_with_role(user):
    group = AuthGroup.objects.first()
    user.set_active_group(group)


def test_save_role(user, person_tags_log_factory):
    group = AuthGroup.objects.first()
    user.set_active_group(group)
    content_type = ContentType.objects.get_for_model(ProblemTag)
    log = person_tags_log_factory(user=user, content_type=content_type, tag_ids=[1])
    log.refresh_from_db()
    assert log.as_role == group.name


def test_save_role__no_user(person_tags_log_factory):
    content_type = ContentType.objects.get_for_model(ProblemTag)
    log = person_tags_log_factory(user=None, content_type=content_type, tag_ids=[1])
    log.refresh_from_db()
    assert log.as_role is None


def test_get_tags(problem_tag_factory, person_tags_log_factory):
    t1 = problem_tag_factory()
    t2 = problem_tag_factory()
    t3 = problem_tag_factory()
    log = person_tags_log_factory(
        tag_ids=[t1.id, t2.id],
        content_type=ContentType.objects.get_for_model(ProblemTag),
    )
    assert set(log.get_tags()) == {t1, t2}


def test_log_problem_tags__add(user_with_role, person, problem_tag_factory):
    t1 = problem_tag_factory()
    t2 = problem_tag_factory()
    person._history_user = user_with_role
    person.problem_tags.add(t1, t2)
    assert PersonTagsLog.objects.filter(
        event=PersonTagsLog.Event.ADD,
        user=user_with_role,
        person=person,
        content_type=ContentType.objects.get_for_model(ProblemTag),
        tag_ids__contains=[t1.id, t2.id],
        tag_ids__len=2,
    ).exists()


def test_log_problem_tags__add__no_user(person, problem_tag_factory):
    t1 = problem_tag_factory()
    person.problem_tags.add(t1)
    assert PersonTagsLog.objects.filter(
        event=PersonTagsLog.Event.ADD,
        user=None,
        person=person,
        content_type=ContentType.objects.get_for_model(ProblemTag),
        tag_ids__contains=[t1.id],
        tag_ids__len=1,
    ).exists()


def test_log_problem_tags__remove(user_with_role, person, problem_tag_factory):
    t1 = problem_tag_factory()
    t2 = problem_tag_factory()
    t3 = problem_tag_factory()
    person._history_user = user_with_role
    person.problem_tags.add(t1, t2, t3)
    person.problem_tags.remove(t2, t3)
    assert PersonTagsLog.objects.filter(
        event=PersonTagsLog.Event.REMOVE,
        user=user_with_role,
        person=person,
        content_type=ContentType.objects.get_for_model(ProblemTag),
        tag_ids__contains=[t2.id, t3.id],
        tag_ids__len=2,
    ).exists()


def test_log_problem_tags__remove__no_user(person, problem_tag_factory):
    t1 = problem_tag_factory()
    t2 = problem_tag_factory()
    t3 = problem_tag_factory()
    person.problem_tags.add(t1, t2, t3)
    person.problem_tags.remove(t1, t3)
    assert PersonTagsLog.objects.filter(
        event=PersonTagsLog.Event.REMOVE,
        user=None,
        person=person,
        content_type=ContentType.objects.get_for_model(ProblemTag),
        tag_ids__contains=[t1.id, t3.id],
        tag_ids__len=2,
    ).exists()
