from django.core.management.base import BaseCommand

from ...process import people_to_be_notified, process_payment_notification


class Command(BaseCommand):
    help = "Zprocesuje platby a související události"

    def handle(self, *args, **options):
        # payment notifications
        self.stdout.write("Zpracování notifikací plateb...")
        for person in people_to_be_notified():
            self.stdout.write(f" - {person}")
            process_payment_notification(person)
