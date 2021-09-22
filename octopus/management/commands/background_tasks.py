import logging

from django.core.management.base import BaseCommand
from notification.process import resend_notifications

logger = logging.getLogger()


class Command(BaseCommand):
    help = "Zpracovává různé úlohy na pozadí"

    def handle(self, *args, **options):

        self.stdout.write("Odesílání notifikací...")
        resend_notifications()
