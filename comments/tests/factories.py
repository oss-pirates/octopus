from factory import Faker, SubFactory
from factory.django import DjangoModelFactory

from users.tests.factories import UserFactory

from ..models import Comment, DatedNote


class CommentFactory(DjangoModelFactory):
    author = SubFactory(UserFactory)
    text = Faker("paragraph")

    class Meta:
        model = Comment


class DatedNoteFactory(DjangoModelFactory):
    author = SubFactory(UserFactory)
    text = Faker("paragraph")
    date = Faker("date")

    class Meta:
        model = DatedNote
