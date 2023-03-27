from urllib.parse import urljoin

import requests
from django.conf import settings

from .utils import DryRunMixin, skip_on_dry_run


class MailtrainAPI(DryRunMixin):
    """
    Pomocná třída pro práci s Mailtrain REST API.
    """

    @property
    def api_url(self):
        if not settings.MAILTRAIN_API_URL:
            raise RuntimeError("V konfiguraci chybí MAILTRAIN_API_URL.")
        return settings.MAILTRAIN_API_URL

    @property
    def api_token(self):
        if not settings.MAILTRAIN_API_TOKEN:
            raise RuntimeError("V konfiguraci chybí MAILTRAIN_API_TOKEN.")
        return settings.MAILTRAIN_API_TOKEN

    @property
    def session(self):
        if not hasattr(self, "_session"):
            self._session = requests.Session()
            self._session.headers.update({"access-token": self.api_token})
        return self._session

    def get(self, path):
        url = urljoin(self.api_url, path)
        response = self.session.get(url)
        response.raise_for_status()
        return response.json()

    @skip_on_dry_run
    def rebuild_permissions(self):
        return self.get("rebuild-permissions")
