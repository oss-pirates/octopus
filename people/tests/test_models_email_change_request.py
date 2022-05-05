"""
Tests of model people.EmailChangeRequest
"""

from datetime import datetime, timezone

import pytest
from faker import Faker

from notifications.models import EmailTemplate

from ..models import EmailChangeRequest

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.mark.parametrize(
    "status",
    [
        EmailChangeRequest.Status.DONE,
        EmailChangeRequest.Status.EXPIRED,
        EmailChangeRequest.Status.CANCELLED,
    ],
)
def test_process__wrong_status(email_change_request_factory, status):
    change = email_change_request_factory(status=status)
    with pytest.raises(RuntimeError):
        change.process()


def test_process__contact_email(email_change_request_factory, person_factory):
    registration_email = fake.ascii_email()
    contact_email = fake.ascii_email()
    person = person_factory(
        registration_email=registration_email, contact_email=contact_email
    )
    new_email = fake.ascii_email()
    change = email_change_request_factory(
        target=EmailChangeRequest.Target.CONTACT_EMAIL,
        person=person,
        new_email=new_email,
    )
    change.process()
    change.refresh_from_db(fields=["status"])
    assert change.status == EmailChangeRequest.Status.DONE
    person.refresh_from_db()
    assert person.registration_email == registration_email
    assert person.contact_email == new_email


def test_process__contact_email__cancells_other_requests(
    email_change_request_factory, person_factory
):
    p1 = person_factory()
    p2 = person_factory()
    ch1 = email_change_request_factory(
        target=EmailChangeRequest.Target.CONTACT_EMAIL, person=p1
    )
    ch2 = email_change_request_factory(
        target=EmailChangeRequest.Target.CONTACT_EMAIL, person=p1
    )
    ch3 = email_change_request_factory(
        target=EmailChangeRequest.Target.REGISTRATION_EMAIL, person=p1
    )
    ch4 = email_change_request_factory(
        target=EmailChangeRequest.Target.CONTACT_EMAIL, person=p2
    )
    ch1.process()
    ch1.refresh_from_db(fields=["status"])
    ch2.refresh_from_db(fields=["status"])
    ch3.refresh_from_db(fields=["status"])
    ch4.refresh_from_db(fields=["status"])
    assert ch1.status == EmailChangeRequest.Status.DONE
    assert ch2.status == EmailChangeRequest.Status.CANCELLED
    assert ch3.status == EmailChangeRequest.Status.NEW
    assert ch4.status == EmailChangeRequest.Status.NEW


@pytest.mark.freeze_time("2020-06-10")
def test_send(
    email_change_request_factory, email_template_factory, mailoutbox, snapshot, settings
):
    template = email_template_factory(
        type=EmailTemplate.Type.EMAIL_CHANGE_REQUEST,
        body="Změna emailu: {{ confirmation_url }}",
    )
    change = email_change_request_factory(
        confirmation_url="http://pira.te/{}/", token="ToKeN"
    )
    status = change.send()
    assert status is True
    change.refresh_from_db()
    assert change.sent_at == datetime(2020, 6, 10, tzinfo=timezone.utc)
    assert change.expires_at == datetime(2020, 6, 13, tzinfo=timezone.utc)
    assert len(mailoutbox) == 1
    msg = mailoutbox[0]
    assert msg.from_email == settings.NOREPLY_FROM_EMAIL
    assert list(msg.to) == [change.new_email]
    assert msg.subject == template.subject
    snapshot.assert_match(msg.body)
