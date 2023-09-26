import pytest
from passlib.hash import sha512_crypt

from ..utils import SMTP_PASS_BYTES, make_email_account_password, make_pirate_email

pytestmark = pytest.mark.django_db


def test_make_email_account_password():
    password, hash = make_email_account_password()
    assert len(password) >= SMTP_PASS_BYTES
    assert sha512_crypt.verify(password, hash)


def test_make_pirate_email__person(person_factory):
    person = person_factory(username="Lola.Montez")
    assert make_pirate_email(person) == "lola.montez@pirati.cz"


def test_make_pirate_email__username():
    assert make_pirate_email(username="Hikaru.Nakamura") == "hikaru.nakamura@pirati.cz"
