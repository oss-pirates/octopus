import uuid
from urllib.parse import urljoin

import requests
from django.conf import settings

from .utils import DryRunMixin, skip_on_dry_run


class PelikanAPI(DryRunMixin):
    """
    Pomocná třída pro práci s Pelikan REST API.
    """

    @property
    def api_url(self):
        if not settings.SMS_GATE_URL:
            raise RuntimeError("V konfiguraci chybí SMS_GATE_URL.")
        return settings.SMS_GATE_URL

    @property
    def api_appid(self):
        if not settings.SMS_GATE_APPID:
            raise RuntimeError("V konfiguraci chybí SMS_GATE_APPID.")
        return settings.SMS_GATE_APPID

    @property
    def api_token(self):
        if not settings.SMS_GATE_TOKEN:
            raise RuntimeError("V konfiguraci chybí SMS_GATE_TOKEN.")
        return settings.SMS_GATE_TOKEN

    @skip_on_dry_run()
    def send_sms(self, phone, text):
        url = urljoin(self.api_url, "/v1/send/to-number")
        payload = {
            "application": self.api_appid,
            "token": self.api_token,
            "number": phone,
            "payload": text,
            "receipt": str(uuid.uuid4()),
        }
        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.status_code == 202
