from urllib.parse import urljoin

import requests
from django.conf import settings

from .utils import DryRunMixin


class HeliosAPI(DryRunMixin):
    """
    Pomocná třída pro práci s Helios REST API.
    """

    @property
    def api_url(self):
        if not settings.HELIOS_URL:
            raise RuntimeError("V konfiguraci chybí HELIOS_URL.")
        return urljoin(settings.HELIOS_URL, "/api/")

    @property
    def api_token(self):
        return settings.HELIOS_API_TOKEN

    @property
    def session(self):
        if not hasattr(self, "_session"):
            self._session = requests.Session()
            self._session.headers.update({"Authorization": f"Bearer {self.api_token}"})
        return self._session

    def get(self, path):
        url = urljoin(self.api_url, path)
        response = self.session.get(url)
        response.raise_for_status()
        return response.json()

    def get_elections(self):
        path = "elections/"
        return self.get(path)

    def get_election(self, uuid):
        path = f"elections/{uuid}/voters/"
        return self.get(path)
