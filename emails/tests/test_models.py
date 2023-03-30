import pytest
from django.db.utils import IntegrityError
from passlib.hash import sha512_crypt

from ..models import EmailAccount
from ..utils import SMTP_PASS_BYTES

pytestmark = pytest.mark.django_db


def test_email_account__save__mailbox__password_not_empty(email_account_factory):
    email_account = email_account_factory(type=EmailAccount.Type.MAILBOX, password=None)
    assert len(email_account.password) > SMTP_PASS_BYTES


def test_email_account__save__mailbox__has_smtp(email_account_factory):
    email_account = email_account_factory(
        type=EmailAccount.Type.MAILBOX, has_smtp=False
    )
    assert email_account.has_smtp


def test_email_account__save__has_smtp__password_not_empty(email_account_factory):
    email_account = email_account_factory(
        type=EmailAccount.Type.ALIAS, has_smtp=True, password=None
    )
    assert len(email_account.password) > SMTP_PASS_BYTES


def test_email_account__unique_active_email(email_account_factory):
    email = "please@mail.me"
    email_account_factory(email=email, is_active=False)
    email_account_factory(email=email, is_active=False)
    email_account_factory(email=email, is_active=True)
    with pytest.raises(IntegrityError):
        email_account_factory(email=email, is_active=True)


def test_email_account__reset_password(email_account):
    password = email_account.reset_password()
    email_account.refresh_from_db(fields=["password"])
    assert len(password) >= SMTP_PASS_BYTES
    assert sha512_crypt.verify(password, email_account.password)
