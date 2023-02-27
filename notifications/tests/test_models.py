from datetime import datetime, timezone

import pytest
from django.utils.safestring import mark_safe
from passlib.hash import sha512_crypt

from shared.utils import SMTP_PASS_BYTES

from ..models import EmailTemplate

pytestmark = pytest.mark.django_db


def test_email_template__render__no_context(email_template_factory):
    text = "Hi! That's all folks :-)"
    email = email_template_factory(body=text)
    assert email.render() == text


def test_email_template__render__with_context(email_template_factory):
    text = "Hi {{ name }}!"
    email = email_template_factory(body=text)
    context = {"name": "Bob"}
    assert email.render(context) == "Hi Bob!"


def test_email_template__render__html_context(email_template_factory):
    text = "Hi {{ name }}!"
    email = email_template_factory(body=text)
    context = {"name": "<b>Alice</b>"}
    assert email.render(context) == "Hi &lt;b&gt;Alice&lt;/b&gt;!"


def test_email_template__render__safe_html_context(email_template_factory):
    text = "Hi {{ name }}!"
    email = email_template_factory(body=text)
    context = {"name": mark_safe("<b>Alice</b>")}
    assert email.render(context) == "Hi <b>Alice</b>!"


def test_email_template__render__markdown(email_template_factory):
    text = "Make _italic_ or **bold** cool!"
    email = email_template_factory(body=text, format=EmailTemplate.Format.MARKDOWN)
    assert (
        email.render() == "<p>Make <em>italic</em> or <strong>bold</strong> cool!</p>"
    )


def test_email_template__render__markdown__with_context(email_template_factory):
    text = "Just for **{{ name }}**!"
    email = email_template_factory(body=text, format=EmailTemplate.Format.MARKDOWN)
    context = {"name": "Bob"}
    assert email.render(context) == "<p>Just for <strong>Bob</strong>!</p>"


def test_email_template__render__markdown__html_context(email_template_factory):
    text = "Hi _{{ name }}_!"
    email = email_template_factory(body=text, format=EmailTemplate.Format.MARKDOWN)
    context = {"name": "<b>Alice</b>"}
    assert email.render(context) == "<p>Hi <em>&lt;b&gt;Alice&lt;/b&gt;</em>!</p>"


def test_email_template__render__markdown__safe_html_context(email_template_factory):
    text = "Hi _{{ name }}_!"
    email = email_template_factory(body=text, format=EmailTemplate.Format.MARKDOWN)
    context = {"name": mark_safe("<b>Alice</b>")}
    assert email.render(context) == "<p>Hi <em><b>Alice</b></em>!</p>"


@pytest.mark.freeze_time("2020-04-01")
def test_notification__send__email(mailoutbox, notification, settings):
    status = notification.send()
    assert status == 1
    notification.refresh_from_db(fields=["sent_at"])
    assert notification.sent_at == datetime(2020, 4, 1, tzinfo=timezone.utc)
    assert len(mailoutbox) == 1
    msg = mailoutbox[0]
    assert msg.subject == notification.subject
    assert msg.body == notification.body
    assert msg.from_email == settings.DEFAULT_FROM_EMAIL
    assert list(msg.to) == [notification.recipient]


@pytest.mark.freeze_time("2021-03-05")
def test_notification__send__email_advanced(mailoutbox, notification_factory):
    notification = notification_factory(
        subject="Subj",
        body="Content",
        is_html=True,
        recipient="to@localhost",
        copy_recipient="copy@localhost",
        hidden_recipient="hide@localhost",
    )
    status = notification.send()
    assert status == 1
    notification.refresh_from_db(fields=["sent_at"])
    assert notification.sent_at == datetime(2021, 3, 5, tzinfo=timezone.utc)
    assert len(mailoutbox) == 1
    msg = mailoutbox[0]
    assert msg.subject == "Subj"
    assert msg.body == "Content"
    assert list(msg.to) == ["to@localhost"]
    assert list(msg.cc) == ["copy@localhost"]
    assert list(msg.bcc) == ["hide@localhost"]


def test_notification__send__email__failed(mailoutbox, notification_factory):
    notification = notification_factory(recipient=None)
    status = notification.send()
    assert status == 0
    notification.refresh_from_db(fields=["sent_at"])
    assert notification.sent_at is None
    assert len(mailoutbox) == 0


def test_email_account__default_unusable_password(email_account):
    assert len(email_account.smtp_password) > 1


def test_email_account__reset_smtp_password(email_account):
    password = email_account.reset_smtp_password()
    email_account.refresh_from_db(fields=["smtp_password"])
    assert len(password) >= SMTP_PASS_BYTES
    assert sha512_crypt.verify(password, email_account.smtp_password)
