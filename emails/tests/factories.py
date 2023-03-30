from factory import Faker
from factory.django import DjangoModelFactory

from ..models import EmailAccount


class EmailAccountFactory(DjangoModelFactory):
    type = EmailAccount.Type.ALIAS
    email = Faker("ascii_email")

    class Meta:
        model = EmailAccount
