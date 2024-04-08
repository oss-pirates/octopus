from datetime import date, timedelta

from celery import shared_task
from celery.utils.log import get_task_logger
from django.conf import settings
from fiobank import FioBank

from notifications.models import Notification

from .models import Payment
from .process import (
    create_summary_email_to_ao,
    create_summary_email_to_koks,
    create_summary_email_to_pos,
    people_to_be_notified,
    people_to_be_reminded,
    people_to_be_suspended,
    people_with_overdue_payment,
    process_payment_notification,
    process_payment_reminder,
    process_suspension,
)

logger = get_task_logger(__name__)


def last_payment_date_or_yesterday():
    last = Payment.objects.all().order_by("-date").first()
    if last is not None:
        return last.date.isoformat()
    return (date.today() - timedelta(days=1)).isoformat()


@shared_task
def fetch_payments(date_from=None, date_to=None):
    """
    Fetch and pair payments
    """
    if not settings.FIO_TOKEN:
        logger.warning("Tried to fetch payments without FIO_TOKEN.")
        return

    if date_from is None and date_to is None:
        date_from = last_payment_date_or_yesterday()
        date_to = date.today().isoformat()
    elif date_from is not None and date_to is None:
        date_to = date_from

    logger.info(f"Fetching payments from {date_from} to {date_to}")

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
            logger.info(
                f" . ID {transaction['transaction_id']} skipped (already exists)"
            )
            continue

        del transaction["original_amount"]
        del transaction["original_currency"]

        payment = Payment.objects.create(**transaction)
        payments.append(payment)

        logger.info(f" + ID {transaction['transaction_id']} imported")

    logger.info("Pairing new payments")

    for payment in payments:
        if payment.status == Payment.Status.NEW:
            is_paired = payment.try_auto_pair()
            if is_paired:
                logger.info(f" + paired {payment} with {payment.person}")
            else:
                logger.info(f" - missing person for {payment}")
        else:
            logger.info(f" - wrong status '{payment.status}' for {payment}")


@shared_task
def process_payments():
    """
    Process payments and related events
    """
    logger.info("Zpracování notifikací plateb před splatností...")
    for person in people_to_be_notified():
        logger.info(f" - {person}")
        process_payment_notification(person)

    logger.info("Zpracování upozornění na platby po splatnosti...")
    for person in people_to_be_reminded():
        logger.info(f" - {person}")
        process_payment_reminder(person)

    logger.info("Zpracování pozastavení členství...")
    for person in people_to_be_suspended():
        logger.info(f" - {person}")
        process_suspension(person)


@shared_task
def payments_summary_to_ao():
    """
    Send payments summary email to AO
    """
    today = date.today()
    year, week, weekday = today.isocalendar()

    mark = f"overdue_payments_ao_y-{year}_w-{week}_d-{weekday}"
    if not Notification.objects.filter(mark=mark).exists():
        email = create_summary_email_to_ao(mark)
        try:
            email.send()
        except Exception:
            logger.error("Payments summary email send failed.", exc_info=True)


@shared_task
def payments_summary_to_koks():
    """
    Send payments summary email to KoKS
    """
    today = date.today()
    year, week, weekday = today.isocalendar()

    all_people = people_with_overdue_payment()

    for team in {p.region for p in all_people if p.region}:
        mark = f"overdue_payments_koks_team-{team.id}_y-{year}_w-{week}_d-{weekday}"
        if not Notification.objects.filter(mark=mark).exists():
            people = [p for p in all_people if p.region == team]
            email = create_summary_email_to_koks(mark, people, team)
            try:
                email.send()
            except Exception:
                logger.error("Payments summary email send failed.", exc_info=True)


@shared_task
def payments_summary_to_pos():
    """
    Send payments summary email to POS
    """
    today = date.today()
    year, week, weekday = today.isocalendar()

    all_people = people_with_overdue_payment()

    for team in {p.region for p in all_people if p.region}:
        mark = f"overdue_payments_pos_team-{team.id}_y-{year}_w-{week}_d-{weekday}"
        if not Notification.objects.filter(mark=mark).exists():
            people = [p for p in all_people if p.region == team]
            email = create_summary_email_to_pos(mark, people, team)
            try:
                email.send()
            except Exception:
                logger.error("Payments summary email send failed.", exc_info=True)

    for team in {p.district for p in all_people if p.district}:
        mark = f"overdue_payments_pos_team-{team.id}_y-{year}_w-{week}_d-{weekday}"
        if not Notification.objects.filter(mark=mark).exists():
            people = [p for p in all_people if p.district == team]
            email = create_summary_email_to_pos(mark, people, team)
            try:
                email.send()
            except Exception:
                logger.error("Payments summary email send failed.", exc_info=True)
