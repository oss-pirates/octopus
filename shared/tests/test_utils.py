from passlib.hash import sha512_crypt

from ..utils import SMTP_PASS_BYTES, make_smtp_password


def test_make_smtp_password():
    password, hash = make_smtp_password()
    assert len(password) >= SMTP_PASS_BYTES
    assert sha512_crypt.verify(password, hash)
