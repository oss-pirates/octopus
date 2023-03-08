from datetime import datetime, timezone

import pytest

from notifications.models import EmailTemplate
from people.models import PersonEvent

pytestmark = pytest.mark.django_db


def test_registration__default_tokens(registration):
    assert len(registration.next_step_token) > 10
    assert len(registration.confirmation_token) > 10
    assert registration.next_step_token != registration.confirmation_token


@pytest.mark.urls("pj_onboarding.urls")
@pytest.mark.freeze_time("2020-06-10")
def test_registration__send_confirmation_email(
    registration, email_template_factory, mailoutbox, settings
):
    settings.ONBOARDING_URL = "https://onbo.url"
    template = email_template_factory(
        type=EmailTemplate.Type.REGISTRATION_CONFIRMATION,
        body="Potvrzení registrace: {{ confirmation_url }}",
    )
    status = registration.send_confirmation_email()
    assert status is True
    registration.refresh_from_db()
    assert registration.confirmation_sent_at == datetime(
        2020, 6, 10, tzinfo=timezone.utc
    )
    assert len(mailoutbox) == 1
    msg = mailoutbox[0]
    assert msg.from_email == settings.NOREPLY_FROM_EMAIL
    assert list(msg.to) == [registration.person.registration_email]
    assert msg.subject == template.subject
    body = f"<p>Potvrzení registrace: {settings.ONBOARDING_URL}/jdu-do-toho/{registration.confirmation_token}/</p>"
    assert msg.body == body


@pytest.mark.freeze_time("2023-01-22T14:15:16")
def test_registration__finish(registration):
    registration.finish()
    registration.refresh_from_db()
    assert registration.is_finished
    assert registration.finished_at == datetime(
        2023, 1, 22, 14, 15, 16, tzinfo=timezone.utc
    )
    assert registration.person.personevent_set.filter(
        event=PersonEvent.Event.REGISTRATION
    ).exists()
