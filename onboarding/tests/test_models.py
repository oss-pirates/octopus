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
def test_registration__finish(
    person_factory, registration_factory, mocker, django_capture_on_commit_callbacks
):
    m_verify = mocker.patch("onboarding.models.verify_email_in_keycloak")
    m_forum = mocker.patch("onboarding.models.create_forum_user")
    m_subscribe = mocker.patch("onboarding.models.subscribe_newsletter")
    person = person_factory(is_active=False)
    registration = registration_factory(person=person)
    with django_capture_on_commit_callbacks(execute=True):
        registration.finish()
    registration.refresh_from_db()
    person.refresh_from_db(fields=["is_active"])
    assert registration.is_finished
    assert registration.finished_at == datetime(
        2023, 1, 22, 14, 15, 16, tzinfo=timezone.utc
    )
    assert person.is_active is True
    assert person.personevent_set.filter(event=PersonEvent.Event.REGISTRATION).exists()
    m_verify.delay.assert_called_once_with(person.id)
    m_forum.delay.assert_called_once_with(person.id)
    m_subscribe.delay.assert_not_called()


def test_registration__finish__subscribe_main_newsletter(
    registration_factory, mocker, settings, django_capture_on_commit_callbacks
):
    mocker.patch("onboarding.models.verify_email_in_keycloak")
    mocker.patch("onboarding.models.create_forum_user")
    m_subscribe = mocker.patch("onboarding.models.subscribe_newsletter")
    registration = registration_factory(subscribe_newsletter=True)
    with django_capture_on_commit_callbacks(execute=True):
        registration.finish()
    m_subscribe.delay.assert_called_once_with(
        registration.person.id, settings.MAIN_MAILTRAIN_LIST_ID, False
    )


def test_registration__finish__subscribe_region_newsletter(
    registration_factory,
    person_wht,
    mocker,
    settings,
    django_capture_on_commit_callbacks,
):
    mocker.patch("onboarding.models.verify_email_in_keycloak")
    mocker.patch("onboarding.models.create_forum_user")
    m_subscribe = mocker.patch("onboarding.models.subscribe_newsletter")
    person_wht.region.mailtrain_list_id = "abcdef"
    registration = registration_factory(subscribe_newsletter=True, person=person_wht)
    with django_capture_on_commit_callbacks(execute=True):
        registration.finish()
    m_subscribe.delay.assert_has_calls(
        [
            mocker.call(registration.person.id, settings.MAIN_MAILTRAIN_LIST_ID, False),
            mocker.call(registration.person.id, "abcdef", False),
        ]
    )


@pytest.mark.parametrize("contact_by_koks", [True, False])
def test_registration__finish__sms_info(
    person_factory,
    registration_factory,
    mocker,
    contact_by_koks,
    django_capture_on_commit_callbacks,
):
    m_verify = mocker.patch("onboarding.models.verify_email_in_keycloak")
    m_forum = mocker.patch("onboarding.models.create_forum_user")
    m_subscribe = mocker.patch("onboarding.models.subscribe_newsletter")
    person = person_factory(is_active=False, contact_by_koks=contact_by_koks)
    registration = registration_factory(person=person)
    with django_capture_on_commit_callbacks(execute=True):
        registration.finish()
    registration.refresh_from_db()
    person.refresh_from_db(fields=["sms_info"])
    assert person.sms_info is contact_by_koks
