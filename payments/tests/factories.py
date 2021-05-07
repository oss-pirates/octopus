from factory import Faker
from factory.django import DjangoModelFactory

from ..models import Payment


class PaymentFactory(DjangoModelFactory):
    transaction_id = Faker("ean")
    date = Faker("date_this_decade")
    amount = Faker("random_number", digits=4, fix_len=True)
    currency = "CZK"

    class Meta:
        model = Payment
