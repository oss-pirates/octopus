from factory import Faker
from factory.django import DjangoModelFactory

from ..models import EmailTemplate


class EmailTemplateFactory(DjangoModelFactory):
    type = EmailTemplate.PAYMENT_NOTIFICATION
    subject = "Test notification"
    body = "Test content."

    class Meta:
        model = EmailTemplate
