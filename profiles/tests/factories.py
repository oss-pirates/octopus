from factory import Faker, SubFactory
from factory.django import DjangoModelFactory

from people.tests.factories import PersonFactory

from ..models import Profile


class ProfileFactory(DjangoModelFactory):
    person = SubFactory(PersonFactory)
    email = Faker("ascii_email")
    phone = Faker("phone_number")
    facebook_url = Faker("uri")
    twitter_url = Faker("uri")
    instagram_url = Faker("uri")
    text_short = Faker("job")
    text_long = Faker("paragraph")

    class Meta:
        model = Profile
