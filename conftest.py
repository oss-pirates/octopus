from pytest_factoryboy import register

from people.tests.factories import PersonEventFactory, PersonFactory

register(PersonFactory)
register(PersonEventFactory)
