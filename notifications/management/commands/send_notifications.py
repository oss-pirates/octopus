import logging

from django.core.management.base import BaseCommand

from ...models import Notification

logger = logging.getLogger()


class Command(BaseCommand):
    help = "Odešle notifikace (které se nepodařilo odeslat)"

    def handle(self, *args, **options):
        self.stdout.write("Odesílání notifikací...")
        for notification in Notification.objects.filter(sent_at=None):
            self.stdout.write(f" - {notification}")
            try:
                notification.send()
            except Exception:
                logger.error("Notification send failed.")
