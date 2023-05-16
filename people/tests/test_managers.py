import pytest

pytestmark = pytest.mark.django_db

from ..models import Person


@pytest.fixture
def people(person_factory):
    return {
        "person": person_factory(status=Person.Status.PERSON),
        "supporter": person_factory(status=Person.Status.SUPPORTER),
        "member": person_factory(status=Person.Status.MEMBER),
        "suspended_member": person_factory(status=Person.Status.SUSPENDED_MEMBER),
        "suspended_supporter": person_factory(status=Person.Status.SUSPENDED_SUPPORTER),
        "dead": person_factory(status=Person.Status.DEAD),
    }


def test_person__members_like(people):
    assert set(Person.objects.members_like()) == {
        people["member"],
        people["suspended_member"],
    }


def test_person__supporters_like(people):
    assert set(Person.objects.supporters_like()) == {
        people["supporter"],
        people["suspended_supporter"],
    }


def test_person__members(people):
    assert set(Person.objects.members()) == {people["member"]}


def test_person__supporters(people):
    assert set(Person.objects.supporters()) == {people["supporter"]}


def test_person__visible_in_directory(people):
    assert set(Person.objects.visible_in_directory()) == {
        people["member"],
        people["suspended_member"],
        people["supporter"],
        people["suspended_supporter"],
    }


def test_person__active(person_factory):
    p1 = person_factory(is_active=True)
    person_factory(is_active=False)
    p3 = person_factory(is_active=True)
    assert set(Person.objects.active()) == {p1, p3}
