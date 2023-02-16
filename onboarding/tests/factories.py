from factory import SubFactory
from factory.django import DjangoModelFactory

from people.tests.factories import PersonFactory

from ..models import Registration


class RegistrationFactory(DjangoModelFactory):
    person = SubFactory(PersonFactory)

    class Meta:
        model = Registration
