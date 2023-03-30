from passlib.hash import sha512_crypt

from ..utils import SMTP_PASS_BYTES, make_email_account_password


def test_make_email_account_password():
    password, hash = make_email_account_password()
    assert len(password) >= SMTP_PASS_BYTES
    assert sha512_crypt.verify(password, hash)
