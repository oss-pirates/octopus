from datetime import date, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from fiobank import FioBank

from ...models import Payment


def last_payment_date_or_yesterday():
    last = Payment.objects.all().order_by("-date").first()
    if last is not None:
        return last.date.isoformat()
    return (date.today() - timedelta(days=1)).isoformat()


class Command(BaseCommand):
    help = "Stáhne platby členských příspěvků z API banky."

    def add_arguments(self, parser):
        parser.add_argument(
            "date",
            nargs="*",
            type=date.fromisoformat,
            help="zadej: žádné datum pro rozsah <včera - dnes>; 1 datum pro konkrétní den; 2 data pro rozsah <od - do>; vše v ISO (např. 2021-12-31)",
        )

    def handle(self, *args, **options):
        if not settings.FIO_TOKEN:
            raise CommandError("V konfiguraci chybí FIO_TOKEN.")

        num_dates = len(options["date"])
        if num_dates == 0:
            date_from = last_payment_date_or_yesterday()
            date_to = date.today().isoformat()
        elif num_dates == 1:
            date_from = options["date"][0].isoformat()
            date_to = date_from
        elif num_dates == 2:
            date_from = options["date"][0].isoformat()
            date_to = options["date"][1].isoformat()
        else:
            raise CommandError("More than two dates provided!")

        self.stdout.write(f"Fetching payments from {date_from} to {date_to}")

        fio = FioBank(token=settings.FIO_TOKEN)

        # Fio dnes nějak zlobí a na první pokus selže spojení, tak to zkusíme ještě jednou
        try:
            transactions = fio.period(date_from, date_to)
        except OSError:
            transactions = fio.period(date_from, date_to)

        payments = []

        for transaction in transactions:
            if Payment.objects.filter(
                transaction_id=transaction["transaction_id"]
            ).exists():
                self.stdout.write(
                    f" . ID {transaction['transaction_id']} skipped (already exists)"
                )
                continue

            del transaction["original_amount"]
            del transaction["original_currency"]

            payment = Payment.objects.create(**transaction)
            payments.append(payment)

            self.stdout.write(f" + ID {transaction['transaction_id']} imported")

        self.stdout.write("\nPairing new payments")

        for payment in payments:
            if payment.status == Payment.Status.NEW:
                is_paired = payment.try_auto_pair()
                if is_paired:
                    self.stdout.write(f" + paired {payment} with {payment.person}")
                else:
                    self.stdout.write(f" - missing person for {payment}")
            else:
                self.stdout.write(f" - wrong status '{payment.status}' for {payment}")

        self.stdout.write(self.style.SUCCESS("\nDone!"))
