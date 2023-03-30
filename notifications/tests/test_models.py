from datetime import datetime, timezone

import pytest
from django.utils.safestring import mark_safe

pytestmark = pytest.mark.django_db


def test_email_template__render__no_context(email_template_factory):
    text = "Make _italic_ or **bold**!"
    email = email_template_factory(body=text)
    assert email.render() == "<p>Make <em>italic</em> or <strong>bold</strong>!</p>"


def test_email_template__render__with_context(email_template_factory):
    text = "Just for **{{ name }}**!"
    email = email_template_factory(body=text)
    context = {"name": "Bob"}
    assert email.render(context) == "<p>Just for <strong>Bob</strong>!</p>"


def test_email_template__render__html_context(email_template_factory):
    text = "Hi _{{ name }}_!"
    email = email_template_factory(body=text)
    context = {"name": "<b>Alice</b>"}
    assert email.render(context) == "<p>Hi <em>&lt;b&gt;Alice&lt;/b&gt;</em>!</p>"


def test_email_template__render__safe_html_context(email_template_factory):
    text = "Hi _{{ name }}_!"
    email = email_template_factory(body=text)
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
