"""
Tests of model messsaging.MessageTemplate
"""

import pytest
from django.contrib.auth.models import Group as AuthGroup

from ..models import MessageTemplate

pytestmark = pytest.mark.django_db


def test_save_role(user, message_template_factory):
    group = AuthGroup.objects.first()
    user.set_active_group(group)
    template = message_template_factory(user=user)
    template.refresh_from_db()
    assert template.as_role == group.name


@pytest.mark.parametrize(
    "sms_body, expected",
    [
        (
            "Krátký zprávy zůstanou s diakritikou že ano.",
            "Krátký zprávy zůstanou s diakritikou že ano.",
        ),
        (
            "Delší zprávy nad 70 znaků o diakritiku přijdou. Je to limit v kódování SMS.",
            "Delsi zpravy nad 70 znaku o diakritiku prijdou. Je to limit v kodovani SMS.",
        ),
    ],
)
def test_save__clean_sms_body(sms_body, expected, message_template_factory):
    template = message_template_factory(sms_body=sms_body)
    template.refresh_from_db()
    assert template.sms_body == expected


@pytest.mark.parametrize(
    "is_shared, is_public, expected_is_shared, expected_is_public",
    [
        (False, False, False, False),
        (False, True, False, True),
        (True, True, True, True),
        (True, False, True, True),
    ],
)
def test_save__shared_is_always_public(
    message_template_factory,
    is_shared,
    is_public,
    expected_is_shared,
    expected_is_public,
):
    template = message_template_factory(is_shared=is_shared, is_public=is_public)
    assert template.is_shared is expected_is_shared
    assert template.is_public is expected_is_public


@pytest.mark.parametrize(
    "is_shared, is_public",
    [(False, False), (False, True), (True, False), (True, True)],
)
def test_save__voting_is_always_shared_not_public(
    message_template_factory, is_shared, is_public
):
    template = message_template_factory(
        type=MessageTemplate.Type.VOTING, is_shared=is_shared, is_public=is_public
    )
    assert template.is_public is True
    assert template.is_shared is False
