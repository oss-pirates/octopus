from datetime import date

import pytest

from people.models import Person, PersonEvent
from people.tests.utils import create_suspended_member_by_payment

from ..models import Payment

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def person_events_side_effects_mock(mocker):
    mocker.patch("people.models.person_event.process_email_account")
    mocker.patch("people.models.person_event.process_team_membership")
    mocker.patch("people.models.person_event.send_person_event_notifications")


def test_payment__create__sufficient_amount(payment_factory):
    payment = payment_factory(amount=200)
    assert payment.status == Payment.Status.NEW


def test_payment__create__insufficient_amount(payment_factory):
    payment = payment_factory(amount=199)
    assert payment.status == Payment.Status.INSUFFICIENT


def test_payment__save__insufficient_amount(payment_factory):
    payment = payment_factory(amount=199)
    assert payment.status == Payment.Status.INSUFFICIENT
    payment.status = Payment.Status.RETURNED
    payment.save()
    payment.refresh_from_db(fields=["status"])
    assert payment.status == Payment.Status.RETURNED


def test_payment__create__outgoing(payment_factory):
    payment = payment_factory(amount=-500)
    assert payment.status == Payment.Status.OUTGOING


def test_payment__find_person__wrong_variable_symbol(payment_factory):
    payment = payment_factory(variable_symbol="bambilion")
    assert payment.find_person() is None


def test_payment__find_person__unknown(person_factory, payment_factory):
    person_factory(forum_id=666)
    payment = payment_factory(variable_symbol=1984)
    assert payment.find_person() is None


def test_payment__find_person__match(person_factory, payment_factory):
    person = person_factory(forum_id=42)
    payment = payment_factory(variable_symbol=42)
    assert payment.find_person() == person


def test_payment__pair_with_person__first_payment(person_factory, payment_factory):
    person = person_factory(last_payment=None, next_payment=None)
    payment = payment_factory(date=date(1999, 3, 7))
    payment.pair_with_person(person)
    payment.refresh_from_db()
    assert payment.status == Payment.Status.PAIRED
    assert payment.person == person
    assert payment.is_paired_automatically is False
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_RECEIVED,
        person=person,
        date=payment.date,
        set_by=None,
        is_auto=False,
        note=f"ID transakce: {payment.transaction_id}",
    ).exists()
    person.refresh_from_db()
    assert person.last_payment == date(1999, 3, 7)
    assert person.next_payment == date(2000, 3, 7)
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_PAIRED,
        person=person,
        date=date.today(),
        set_by=None,
        is_auto=False,
        note=f"ID transakce: {payment.transaction_id}",
    ).exists()


def test_payment__pair_with_person__in_time_payment(person_factory, payment_factory):
    person = person_factory(
        last_payment=date(1999, 2, 3), next_payment=date(2000, 2, 10)
    )
    payment = payment_factory(date=date(2000, 2, 5))
    payment.pair_with_person(person)
    payment.refresh_from_db()
    assert payment.status == Payment.Status.PAIRED
    assert payment.person == person
    assert payment.is_paired_automatically is False
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_RECEIVED,
        person=person,
        date=date(2000, 2, 5),
        set_by=None,
        is_auto=False,
        note=f"ID transakce: {payment.transaction_id}",
    ).exists()
    person.refresh_from_db()
    assert person.last_payment == date(2000, 2, 5)
    assert person.next_payment == date(2001, 2, 10)
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_PAIRED,
        person=person,
        date=date.today(),
        set_by=None,
        is_auto=False,
        note=f"ID transakce: {payment.transaction_id}",
    ).exists()


def test_payment__pair_with_person__late_payment(person_factory, payment_factory):
    person = person_factory(
        last_payment=date(1999, 3, 6), next_payment=date(2000, 3, 11)
    )
    payment = payment_factory(date=date(2000, 4, 8))
    payment.pair_with_person(person)
    payment.refresh_from_db()
    assert payment.status == Payment.Status.PAIRED
    assert payment.person == person
    assert payment.is_paired_automatically is False
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_RECEIVED,
        person=person,
        date=date(2000, 4, 8),
        set_by=None,
        is_auto=False,
        note=f"ID transakce: {payment.transaction_id}",
    ).exists()
    person.refresh_from_db()
    assert person.last_payment == date(2000, 4, 8)
    assert person.next_payment == date(2001, 3, 11)
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_PAIRED,
        person=person,
        date=date.today(),
        set_by=None,
        is_auto=False,
        note=f"ID transakce: {payment.transaction_id}",
    ).exists()


def test_payment__pair_with_person__historical_payment(person_factory, payment_factory):
    person = person_factory(
        last_payment=date(2000, 5, 10), next_payment=date(2001, 6, 1)
    )
    payment = payment_factory(date=date(1999, 4, 25))
    payment.pair_with_person(person)
    payment.refresh_from_db()
    assert payment.status == Payment.Status.PAIRED
    assert payment.person == person
    assert payment.is_paired_automatically is False
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_RECEIVED,
        person=person,
        date=date(1999, 4, 25),
        set_by=None,
        is_auto=False,
        note=f"ID transakce: {payment.transaction_id}",
    ).exists()
    person.refresh_from_db()
    assert person.last_payment == date(2000, 5, 10)
    assert person.next_payment == date(2001, 6, 1)
    assert not PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_PAIRED
    ).exists()


def test_payment__pair_with_person__repeated_payment(
    person_factory, payment_factory, mocker
):
    m_send_mail = mocker.patch("payments.models.send_payment_repeated_email")
    person = person_factory(
        last_payment=date(2000, 1, 1), next_payment=date(2001, 2, 1)
    )
    payment = payment_factory(date=date(2000, 7, 13))
    payment.pair_with_person(person)
    payment.refresh_from_db()
    assert payment.status == Payment.Status.REPEATED
    assert payment.person == person
    assert payment.is_paired_automatically is False
    assert not PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_RECEIVED
    ).exists()
    person.refresh_from_db()
    assert person.last_payment == date(2000, 1, 1)
    assert person.next_payment == date(2001, 2, 1)
    assert not PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_PAIRED
    ).exists()
    m_send_mail.assert_called_once_with(person, payment)


def test_payment__pair_with_person__set_auto(person, payment):
    payment.pair_with_person(person, auto=True)
    payment.refresh_from_db()
    assert payment.status == Payment.Status.PAIRED
    assert payment.person == person
    assert payment.is_paired_automatically is True
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_RECEIVED,
        person=person,
        date=payment.date,
        set_by=None,
        is_auto=True,
        note=f"ID transakce: {payment.transaction_id}",
    ).exists()
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_PAIRED,
        person=person,
        date=date.today(),
        set_by=None,
        is_auto=True,
        note=f"ID transakce: {payment.transaction_id}",
    ).exists()


def test_payment__pair_with_person__set_user(person, payment, user):
    payment.pair_with_person(person, user=user)
    payment.refresh_from_db()
    assert payment.status == Payment.Status.PAIRED
    assert payment.person == person
    assert payment.is_paired_automatically is False
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_RECEIVED,
        person=person,
        date=payment.date,
        set_by=user,
        is_auto=False,
        note=f"ID transakce: {payment.transaction_id}",
    ).exists()
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_PAIRED,
        person=person,
        date=date.today(),
        set_by=user,
        is_auto=False,
        note=f"ID transakce: {payment.transaction_id}",
    ).exists()


@pytest.mark.parametrize(
    "status",
    [
        Payment.Status.INSUFFICIENT,
        Payment.Status.PAIRED,
        Payment.Status.RETURNED,
        Payment.Status.OUTGOING,
    ],
)
def test_payment__pair_with_person__wrong_status(status, person, payment_factory):
    payment = payment_factory(status=status)
    with pytest.raises(ValueError):
        payment.pair_with_person(person)


def test_payment__try_auto_pair__success(person_factory, payment_factory):
    person_factory(forum_id=13)
    payment = payment_factory(variable_symbol=13)
    assert payment.try_auto_pair() is True


def test_payment__try_auto_pair__fail(person_factory, payment_factory):
    person_factory(forum_id=666)
    payment = payment_factory(variable_symbol=1984)
    assert payment.try_auto_pair() is False


@pytest.mark.freeze_time("2020-08-10")
def test_payment__pair_with_person__payment_suspension_end(
    person, person_event_factory, date_gen, payment_factory, email_template_factory
):
    create_suspended_member_by_payment(person, person_event_factory, date_gen)
    person.refresh_from_db()
    person.last_payment = date(2019, 2, 3)
    person.next_payment = date(2020, 2, 10)
    person.save()
    assert person.status == Person.Status.SUSPENDED_MEMBER
    payment = payment_factory(date=date(2020, 8, 9))

    payment.pair_with_person(person)

    payment.refresh_from_db()
    assert payment.status == Payment.Status.PAIRED
    assert payment.person == person
    assert payment.is_paired_automatically is False
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_RECEIVED,
        person=person,
        date=date(2020, 8, 9),
        set_by=None,
        is_auto=False,
        note=f"ID transakce: {payment.transaction_id}",
    ).exists()
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.PAYMENT_PAIRED,
        person=person,
        date=date(2020, 8, 10),
        set_by=None,
        is_auto=False,
        note=f"ID transakce: {payment.transaction_id}",
    ).exists()
    assert PersonEvent.objects.filter(
        event=PersonEvent.Event.SUSPENSION_PAYMENT_END,
        person=person,
        date=date(2020, 8, 10),
    ).exists()
    person.refresh_from_db()
    assert person.last_payment == date(2020, 8, 9)
    assert person.next_payment == date(2021, 2, 10)
    assert person.status == Person.Status.MEMBER
