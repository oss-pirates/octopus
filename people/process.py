import logging

from django.utils.timezone import now

from .models import EmailChangeRequest

logger = logging.getLogger()


def resend_email_change_requests():
    for change in EmailChangeRequest.objects.filter(
        status=EmailChangeRequest.Status.NEW, sent_at=None
    ):
        try:
            change.send()
        except:
            logger.error("Email change request email resend failed.", exc_info=True)


def cleanup_expired_email_change_requests():
    for change in EmailChangeRequest.objects.filter(
        status=EmailChangeRequest.Status.NEW, expires_at__lt=now()
    ):
        change.status = EmailChangeRequest.Status.EXPIRED
        change.save()
