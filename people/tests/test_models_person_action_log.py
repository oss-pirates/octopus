"""
Tests of model people.PersonActionLog
"""

import pytest
from django.contrib.auth.models import Group as AuthGroup
from faker import Faker

pytestmark = pytest.mark.django_db

fake = Faker()


def test_save_role(user, person_action_log_factory):
    group = AuthGroup.objects.first()
    user.set_active_group(group)
    log = person_action_log_factory(user=user)
    log.refresh_from_db()
    assert log.as_role == group.name


def test_copy_person_info(person_action_log, person_factory):
    person = person_factory(
        keycloak_id=fake.uuid4(),
        forum_id=fake.pyint(),
        zulip_id=fake.pyint(),
        mailtrain_id=fake.pyint(),
        codimd_id=fake.uuid4(),
    )
    person_action_log.copy_person_info(person)
    assert person_action_log.octopus_id == person.id
    assert person_action_log.keycloak_id == person.keycloak_id
    assert person_action_log.forum_id == person.forum_id
    assert person_action_log.zulip_id == person.zulip_id
    assert person_action_log.mailtrain_id == person.mailtrain_id
    assert person_action_log.codimd_id == person.codimd_id
