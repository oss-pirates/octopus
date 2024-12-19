from factory import Faker, SubFactory
from factory.django import DjangoModelFactory

from people.tests.factories import PersonFactory

from ..models import Profile


class ProfileFactory(DjangoModelFactory):
    person = SubFactory(PersonFactory)
    email = Faker("ascii_email")
    phone = Faker("phone_number")
    web_url = Faker("uri")
    facebook_url = Faker("uri")
    twitter_url = Faker("uri")
    instagram_url = Faker("uri")
    youtube_url = Faker("uri")
    flickr_url = Faker("uri")
    tiktok_url = Faker("uri")
    mastodon_url = Faker("uri")
    text_short = Faker("job")
    text_long = Faker("paragraph")
    calendar_url = Faker("uri")
    calendar_ical_url = Faker("uri")

    class Meta:
        model = Profile
