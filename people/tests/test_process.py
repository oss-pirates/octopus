from datetime import datetime, timezone

import pytest

from notifications.models import EmailTemplate

from ..models import EmailChangeRequest
from ..process import (
    cleanup_expired_email_change_requests,
    resend_email_change_requests,
)

pytestmark = pytest.mark.django_db


@pytest.mark.freeze_time("2020-02-03")
def test_resend_email_change_requests(
    email_change_request_factory, email_template_factory
):
    email_template_factory(
        type=EmailTemplate.Type.EMAIL_CHANGE_REQUEST,
        body="Změna emailu: {{ confirmation_url }}",
    )
    past = datetime(2020, 1, 1, tzinfo=timezone.utc)
    ch1 = email_change_request_factory(sent_at=past)
    ch2 = email_change_request_factory(sent_at=None)
    resend_email_change_requests()
    ch1.refresh_from_db()
    ch2.refresh_from_db()
    assert ch1.sent_at == past
    assert ch2.sent_at == datetime(2020, 2, 3, tzinfo=timezone.utc)


@pytest.mark.freeze_time("2020-05-04")
def test_cleanup_expired_email_change_requests(email_change_request_factory):
    ch1 = email_change_request_factory(
        expires_at=datetime(2020, 5, 1, tzinfo=timezone.utc)
    )
    ch2 = email_change_request_factory(
        expires_at=datetime(2020, 5, 9, tzinfo=timezone.utc)
    )
    cleanup_expired_email_change_requests()
    ch1.refresh_from_db()
    ch2.refresh_from_db()
    assert ch1.status == EmailChangeRequest.Status.EXPIRED
    assert ch2.status == EmailChangeRequest.Status.NEW


@pytest.mark.freeze_time("2020-09-10")
@pytest.mark.parametrize(
    "status",
    [
        EmailChangeRequest.Status.EXPIRED,
        EmailChangeRequest.Status.DONE,
        EmailChangeRequest.Status.CANCELLED,
    ],
)
def test_cleanup_expired_email_change_requests__ignored_statuses(
    email_change_request_factory,
    status,
):
    change = email_change_request_factory(
        status=status, expires_at=datetime(2020, 2, 4, tzinfo=timezone.utc)
    )
    cleanup_expired_email_change_requests()
    change.refresh_from_db()
    assert change.status == status
