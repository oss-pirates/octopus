from factory import Faker, SubFactory
from factory.django import DjangoModelFactory

from ..models import EmailAccount, EmailDomain


class EmailDomainFactory(DjangoModelFactory):
    name = Faker("domain_name")

    class Meta:
        model = EmailDomain


class EmailAccountFactory(DjangoModelFactory):
    type = EmailAccount.Type.ALIAS
    domain = SubFactory(EmailDomainFactory)
    email = Faker("ascii_email")

    class Meta:
        model = EmailAccount
