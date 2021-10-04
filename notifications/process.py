import logging

from .models import Notification

logger = logging.getLogger()


def resend_notifications():
    for notification in Notification.objects.filter(sent_at=None):
        try:
            notification.send()
        except Exception:
            logger.error("Notification send failed.", exc_info=True)
