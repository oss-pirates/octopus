from django.conf import settings

from .connections import zulip_api


def get_zulip_streams_choices():
    streams = zulip_api.get_public_streams()
    return [(s.stream_id, f"# {s.name}") for s in streams]


def make_zulip_email(person):
    return f"{person.keycloak_id}@zulip.pirati.cz"


def make_zulip_name(person):
    if person.is_verified:
        return person.display_name
    return f"{person.display_name} {settings.ZULIP_NOT_VERIFIED_MARK}"
