from factory import Faker, SubFactory
from factory.django import DjangoModelFactory

from users.tests.factories import UserFactory

from ..models import Message


class MessageFactory(DjangoModelFactory):
    user = SubFactory(UserFactory)
    subject = Faker("sentence")
    body = Faker("paragraph")

    class Meta:
        model = Message
