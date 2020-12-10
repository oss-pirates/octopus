from datetime import date, timedelta

import pytest
from django.core.management import call_command
from pytest_factoryboy import register

from organization.tests.factories import TeamFactory, TeamMembershipFactory
from people.tests.factories import PersonEventFactory, PersonFactory
from users.tests.factories import UserFactory


@pytest.fixture
def date_gen():
    def gen():
        current = date(2020, 1, 1)
        day = timedelta(days=1)
        while True:
            yield current
            current += day

    return gen()


register(UserFactory)
register(PersonFactory)
register(PersonEventFactory)
register(TeamFactory)
register(TeamMembershipFactory)


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        call_command("load_groups")
