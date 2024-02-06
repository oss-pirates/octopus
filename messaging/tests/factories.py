from unittest.mock import patch

from factory import Faker, SubFactory, post_generation
from factory.django import DjangoModelFactory

from users.tests.factories import UserFactory

from ..models import Message, MessageTemplate, SmsCounter, VotingMessage


class MessageFactory(DjangoModelFactory):
    user = SubFactory(UserFactory)
    subject = Faker("sentence")
    body = Faker("paragraph")

    class Meta:
        model = Message


class VotingMessageFactory(DjangoModelFactory):
    user = SubFactory(UserFactory)
    election_uuid = Faker("uuid4")
    subject = Faker("sentence")
    body = Faker("paragraph")
    target_voters = VotingMessage.TargetVoters.ALL
    target_voters_sms = VotingMessage.TargetVoters.ALL

    class Meta:
        model = VotingMessage


class SmsCounterFactory(DjangoModelFactory):
    name = Faker("company")

    class Meta:
        model = SmsCounter


class MessageTemplateFactory(DjangoModelFactory):
    user = SubFactory(UserFactory)
    name = Faker("sentence")
    subject = Faker("sentence")
    body = Faker("paragraph")

    class Meta:
        model = MessageTemplate
