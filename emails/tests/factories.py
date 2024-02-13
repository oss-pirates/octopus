from factory import Faker, SubFactory
from factory.django import DjangoModelFactory

from ..models import EmailAccount, EmailDomain


class EmailDomainFactory(DjangoModelFactory):
    name = "pirati.cz"

    class Meta:
        model = EmailDomain
        django_get_or_create = ("name",)


class EmailAccountFactory(DjangoModelFactory):
    type = EmailAccount.Type.ALIAS
    domain = SubFactory(EmailDomainFactory)
    email = Faker("ascii_email")
    password = Faker("password")

    class Meta:
        model = EmailAccount
