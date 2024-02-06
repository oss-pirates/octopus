import logging
import secrets
from types import SimpleNamespace

from django.conf import settings
from zulip import Client

from .utils import DryRunMixin, skip_on_dry_run

logger = logging.getLogger()


class ZulipAPI(DryRunMixin):
    """
    Pomocná třída pro práci s Zulip REST API.
    """

    OWNER = 100
    ADMIN = 200
    MODERATOR = 300
    MEMBER = 400
    GUEST = 600

    SUCCESS = "success"
    ERROR = "error"

    def __init__(self, api_email, api_key):
        super().__init__()
        self.api_email = api_email
        self.api_key = api_key
        self.api_site = settings.ZULIP_API_SITE

    @property
    def client(self):
        if not hasattr(self, "_client"):
            self._client = Client(
                email=self.api_email, api_key=self.api_key, site=self.api_site
            )
        return self._client

    @skip_on_dry_run()
    def send_message_to_user(self, user_id, message):
        payload = {"type": "private", "to": [user_id], "content": message}
        result = self.client.send_message(payload)
        if result["result"] == ZulipAPI.SUCCESS:
            return True
        else:
            logger.warning(
                "ZulipAPI send_message_to_user failed",
                extra={"payload": payload, "result": result},
            )
            return False

    @skip_on_dry_run()
    def send_message_to_stream(self, stream_id, message):
        payload = {
            "type": "stream",
            "to": stream_id,
            "topic": "oznámení",
            "content": message,
        }
        result = self.client.send_message(payload)
        if result["result"] == ZulipAPI.SUCCESS:
            return True
        else:
            logger.warning(
                "ZulipAPI send_message_to_stream failed",
                extra={"payload": payload, "result": result},
            )
            return False

    def get_user(self, user_id):
        result = self.client.get_user_by_id(user_id)
        if result["result"] == ZulipAPI.SUCCESS:
            return result["user"]
        else:
            logger.warning(
                "ZulipAPI get_user_by_id failed",
                extra={"user_id": user_id, "result": result},
            )
            return None

    @skip_on_dry_run()
    def create_user(self, email, name):
        payload = {
            "email": email,
            "password": secrets.token_urlsafe(32),
            "full_name": name,
        }
        result = self.client.create_user(payload)
        if result["result"] == ZulipAPI.SUCCESS:
            return result["user_id"]
        else:
            logger.error(
                "ZulipAPI create_user failed",
                extra={"payload": payload, "result": result},
            )
            raise RuntimeError

    @skip_on_dry_run()
    def update_user(self, user_id, **kwargs):
        result = self.client.update_user_by_id(user_id, **kwargs)
        if result["result"] == ZulipAPI.SUCCESS:
            return True
        else:
            logger.error(
                "ZulipAPI update_user failed",
                extra={"user_id": user_id, "kwargs": kwargs, "result": result},
            )
            raise RuntimeError

    def get_stream_names(self, stream_ids):
        result = self.client.get_streams()
        if result["result"] == ZulipAPI.SUCCESS:
            return [
                s["name"] for s in result["streams"] if s["stream_id"] in stream_ids
            ]
        else:
            logger.error(
                "ZulipAPI get_streams failed",
                extra={"stream_ids": stream_ids, "result": result},
            )
            raise RuntimeError

    def get_public_streams(self):
        result = self.client.get_streams()
        if result["result"] == ZulipAPI.SUCCESS:
            return [
                SimpleNamespace(**s) for s in result["streams"] if not s["invite_only"]
            ]
        else:
            logger.error("ZulipAPI get_streams failed", extra={"result": result})
            raise RuntimeError

    @skip_on_dry_run()
    def add_subscriptions(self, user_id, stream_names):
        streams = [{"name": name, "description": ""} for name in stream_names]
        result = self.client.add_subscriptions(streams=streams, principals=[user_id])
        if result["result"] == ZulipAPI.SUCCESS:
            return True
        else:
            logger.error(
                "ZulipAPI add_subscriptions failed",
                extra={
                    "user_id": user_id,
                    "stream_names": stream_names,
                    "result": result,
                },
            )
            raise RuntimeError

    @skip_on_dry_run()
    def remove_subscriptions(self, user_id, stream_names):
        result = self.client.remove_subscriptions(
            streams=stream_names, principals=[user_id]
        )
        if result["result"] == ZulipAPI.SUCCESS:
            return True
        else:
            logger.error(
                "ZulipAPI remove_subscriptions failed",
                extra={
                    "user_id": user_id,
                    "stream_names": stream_names,
                    "result": result,
                },
            )
            raise RuntimeError

    def get_stream(self, stream_id):
        for stream in self.get_public_streams():
            if stream.stream_id == stream_id:
                return stream
        return None

    @skip_on_dry_run()
    def deactivate_user(self, user_id):
        result = self.client.deactivate_user_by_id(user_id)
        if result["result"] == ZulipAPI.SUCCESS:
            return True
        elif (
            result["result"] == ZulipAPI.ERROR
            and result["msg"] == "User is deactivated"
        ):
            return True
        else:
            logger.error(
                "ZulipAPI deactivate_user failed",
                extra={"user_id": user_id, "result": result},
            )
            raise RuntimeError

    @skip_on_dry_run()
    def reactivate_user(self, user_id):
        result = self.client.reactivate_user_by_id(user_id)
        if result["result"] == ZulipAPI.SUCCESS:
            return True
        else:
            logger.error(
                "ZulipAPI reactivate_user failed",
                extra={"user_id": user_id, "result": result},
            )
            raise RuntimeError
