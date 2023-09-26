import secrets

from django.conf import settings
from passlib.hash import sha512_crypt

SMTP_SALT_BYTES = 8
SMTP_PASS_BYTES = 12


def make_email_account_password():
    salt = secrets.token_hex(SMTP_SALT_BYTES)
    password = secrets.token_urlsafe(SMTP_PASS_BYTES)
    hash = sha512_crypt.using(salt=salt).hash(password)
    return password, hash


def make_pirate_email(person=None, username=None):
    username = person.username_clean if person else username.lower()
    return f"{username}@{settings.EMAIL_DOMAIN}"
