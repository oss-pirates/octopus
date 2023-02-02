import secrets

from django.conf import settings
from django.urls import reverse
from passlib.hash import sha512_crypt

SMTP_SALT_BYTES = 8
SMTP_PASS_BYTES = 12


def make_smtp_password():
    salt = secrets.token_hex(SMTP_SALT_BYTES)
    password = secrets.token_urlsafe(SMTP_PASS_BYTES)
    hash = sha512_crypt.using(salt=salt).hash(password)
    return password, hash


def change_url(obj, meta=None):
    if meta:
        return reverse(
            f"admin:{meta.app_label}_{meta.model_name}_change", args=(obj.id,)
        )
    return reverse(
        f"admin:{obj._meta.app_label}_{obj._meta.model_name}_change", args=(obj.id,)
    )


def running_octopus():
    return settings.PROJECT_NAME == "pj_octopus"
