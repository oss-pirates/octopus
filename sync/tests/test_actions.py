import pytest
from faker import Faker

from people.models import PersonActionLog

from ..actions import change_username

pytestmark = pytest.mark.django_db

fake = Faker()


def test_change_username(person, user, mocker):
    m_update = mocker.patch("sync.actions.update_username_in_other_systems")
    old_username = person.username
    new_username = fake.user_name()
    change_username(person, new_username, user)
    person.refresh_from_db(fields=["username"])
    assert person.username == new_username
    assert PersonActionLog.objects.filter(
        user=user,
        person=person,
        username=new_username,
        previous_username=old_username,
        octopus_id=person.id,
    )
    m_update.assert_called_once_with(person)


def test_change_username__not_update_systems(person, user, mocker):
    m_update = mocker.patch("sync.actions.update_username_in_other_systems")
    new_username = fake.user_name()
    change_username(person, new_username, user, update_in_systems=False)
    m_update.assert_not_called()
