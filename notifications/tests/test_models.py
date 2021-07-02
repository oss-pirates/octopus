import pytest
from django.utils.safestring import mark_safe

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
