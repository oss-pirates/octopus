from factory import Faker
from factory.django import DjangoModelFactory

from ..models import EmailAccount, EmailTemplate, Notification


class EmailTemplateFactory(DjangoModelFactory):
    type = EmailTemplate.Type.PAYMENT_NOTIFICATION
    subject = "Test notification"
    body = "Test content."

    class Meta:
        model = EmailTemplate


class NotificationFactory(DjangoModelFactory):
    subject = "Test email"
    body = "Test body."
    recipient = "test@localhost"

    class Meta:
        model = Notification


class EmailAccountFactory(DjangoModelFactory):
    email = Faker("ascii_email")

    class Meta:
        model = EmailAccount
