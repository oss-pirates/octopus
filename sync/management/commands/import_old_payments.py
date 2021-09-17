from types import SimpleNamespace

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from sqlalchemy import create_engine, text

from payments.models import Payment
from people.models import Person


def get_payments(conn):
    results = conn.execute(text("SELECT * FROM payments;"))
    return results.fetchall()


class Command(BaseCommand):
    help = "Synchronizuje platby z People"

    def handle(self, *args, **options):

        if not settings.PEOPLE_DB_DSN:
            raise CommandError("V konfiguraci chybí PEOPLE_DB_DSN.")

        import_user = get_user_model().objects.get(person__username="import")

        engine_people = create_engine(settings.PEOPLE_DB_DSN)
        with engine_people.connect() as conn:
            old_payments = get_payments(conn)

        old_payments = [SimpleNamespace(**old) for old in old_payments]

        for payment in Payment.objects.filter(status=Payment.NEW).order_by("date"):
            old = next(p for p in old_payments if str(p.id) == payment.transaction_id)

            if old.person_id:
                try:
                    person = Person.objects.get(forum_id=old.person_id)
                    payment.pair_with_person(person, user=import_user)
                    print("paired", payment, person)
                except Person.DoesNotExist:
                    print("paired", payment, "UNKNOWN", payment.date, old.person_id)
            else:
                print("returned?", payment)
