from factory import Faker
from factory.django import DjangoModelFactory

from ..models import EmailAccount, EmailDomain


class EmailAccountFactory(DjangoModelFactory):
    type = EmailAccount.Type.ALIAS
    email = Faker("ascii_email")

    class Meta:
        model = EmailAccount


class EmailDomainFactory(DjangoModelFactory):
    name = Faker("domain")

    class Meta:
        model = EmailDomain
