from factory import Faker
from factory.django import DjangoModelFactory

from ..models import ApiToken


class ApiTokenFactory(DjangoModelFactory):
    name = Faker("company")

    class Meta:
        model = ApiToken
