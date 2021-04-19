from django.core.management.base import BaseCommand

from ...proces import process_payments


class Command(BaseCommand):
    help = "Zprocesuje platby a související události"

    def handle(self, *args, **options):
        process_payments()
