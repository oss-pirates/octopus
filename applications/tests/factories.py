from factory import SubFactory
from factory.django import DjangoModelFactory

from people.tests.factories import PersonFactory
from users.tests.factories import UserFactory

from ..models import Verification


class VerificationFactory(DjangoModelFactory):
    person = SubFactory(PersonFactory)
    created_by = SubFactory(UserFactory)

    class Meta:
        model = Verification
        inline_args = ("person", "created_by")

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        return model_class.create(*args, **kwargs)
