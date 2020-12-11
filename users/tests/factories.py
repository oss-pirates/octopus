from django.contrib.auth import get_user_model
from factory import Faker, SelfAttribute, SubFactory
from factory.django import DjangoModelFactory

from people.tests.factories import PersonFactory


class UserFactory(DjangoModelFactory):
    sso_id = Faker("uuid4")
    email = Faker("ascii_email")
    first_name = Faker("first_name")
    last_name = Faker("last_name")
    person = SubFactory(PersonFactory, keycloak_id=SelfAttribute("..sso_id"))

    class Meta:
        model = get_user_model()
