from urllib.parse import urljoin

import jwt
import requests
from django.conf import settings

from .utils import DryRunMixin, skip_on_dry_run


class PZAPI(DryRunMixin):
    """
    Pomocná třída pro práci s API Pirátského zkracovače
    """

    @property
    def api_url(self):
        if not settings.PZ_API_URL:
            raise RuntimeError("V konfiguraci chybí PZ_API_URL.")
        return settings.PZ_API_URL

    @property
    def api_secret(self):
        if not settings.PZ_API_SECRET:
            raise RuntimeError("V konfiguraci chybí PZ_API_SECRET.")
        return settings.PZ_API_SECRET

    @property
    def short_url_base(self):
        if not settings.PZ_SHORT_URL:
            raise RuntimeError("V konfiguraci chybí PZ_SHORT_URL.")
        return settings.PZ_SHORT_URL

    @property
    def session(self):
        if not hasattr(self, "_session"):
            self._session = requests.Session()
        return self._session

    def make_token(self, user_keycloak_id):
        data = {"uuid": user_keycloak_id}
        return jwt.encode(data, self.api_secret, algorithm="HS256")

    def post(self, path, json_payload, headers=None):
        url = urljoin(self.api_url, path)
        response = self.session.post(url, json=json_payload, headers=headers)
        response.raise_for_status()
        return response.json()

    @skip_on_dry_run(return_value={"short_url": "https://pirati.cz"})
    def create_shortcut(self, user_keycloak_id, url, title=None):
        headers = {"X-Auth-Token": self.make_token(user_keycloak_id)}
        payload = {"url": url}
        if title:
            payload["title"] = title
        response = self.post("shortcuts", payload, headers)
        response["short_url"] = urljoin(self.short_url_base, response["shortcut"])
        return response
