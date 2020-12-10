from django.contrib.auth import get_user_model
from factory import Faker
from factory.django import DjangoModelFactory


class UserFactory(DjangoModelFactory):
    sso_id = Faker("uuid4")
    email = Faker("ascii_email")
    first_name = Faker("first_name")
    last_name = Faker("last_name")

    class Meta:
        model = get_user_model()
