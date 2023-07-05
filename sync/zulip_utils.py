from .connections import zulip_api


def get_zulip_streams_choices():
    streams = zulip_api.get_public_streams()
    return [(s.stream_id, f"# {s.name}") for s in streams]
