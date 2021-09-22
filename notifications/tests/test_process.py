from datetime import datetime

import pytest
import pytz

from ..process import resend_notifications

pytestmark = pytest.mark.django_db


@pytest.mark.freeze_time("2020-02-03")
def test_resend_notifications(notification_factory):
    past = datetime(2020, 1, 1, tzinfo=pytz.UTC)
    n1 = notification_factory(sent_at=past)
    n2 = notification_factory(sent_at=None)
    resend_notifications()
    n1.refresh_from_db()
    n2.refresh_from_db()
    assert n1.sent_at == past
    assert n2.sent_at == datetime(2020, 2, 3, tzinfo=pytz.UTC)
