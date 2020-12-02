from datetime import date, timedelta

import pytest
from pytest_factoryboy import register

from organization.tests.factories import TeamFactory, TeamMembershipFactory
from people.tests.factories import PersonEventFactory, PersonFactory


@pytest.fixture
def date_gen():
    def gen():
        current = date(2020, 1, 1)
        day = timedelta(days=1)
        while True:
            yield current
            current += day

    return gen()


register(PersonFactory)
register(PersonEventFactory)
register(TeamFactory)
register(TeamMembershipFactory)
