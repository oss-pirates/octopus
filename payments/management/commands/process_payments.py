from django.core.management.base import BaseCommand

from ...process import (
    people_to_be_notified,
    people_to_be_reminded,
    process_payment_notification,
    process_payment_reminder,
)


class Command(BaseCommand):
    help = "Zprocesuje platby a související události"

    def handle(self, *args, **options):
        # payment notifications
        self.stdout.write("Zpracování notifikací plateb před splatností...")
        for person in people_to_be_notified():
            self.stdout.write(f" - {person}")
            process_payment_notification(person)

        # payment reminders
        self.stdout.write("Zpracování upozornění na platby po splatnosti...")
        for person in people_to_be_reminded():
            self.stdout.write(f" - {person}")
            process_payment_reminder(person)
