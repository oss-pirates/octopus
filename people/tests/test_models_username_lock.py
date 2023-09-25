"""
Tests of model people.UsernameLock
"""

import pytest

pytestmark = pytest.mark.django_db


def test_username_clean(username_lock_factory):
    lock = username_lock_factory(username="Henry.Morgan")
    assert lock.username_clean == "henry.morgan"
