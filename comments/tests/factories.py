from factory import Faker, SubFactory
from factory.django import DjangoModelFactory

from users.tests.factories import UserFactory

from ..models import Comment


class CommentFactory(DjangoModelFactory):
    author = SubFactory(UserFactory)
    text = Faker("paragraph")

    class Meta:
        model = Comment
