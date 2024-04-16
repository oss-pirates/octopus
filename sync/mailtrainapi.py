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

    def post(self, path, data):
        url = urljoin(self.api_url, path)
        response = self.session.post(url, data=data)
        response.raise_for_status()
        return response.json()

    @skip_on_dry_run()
    def rebuild_permissions(self):
        return self.get("rebuild-permissions")

    @skip_on_dry_run()
    def subscribe(
        self,
        list_id,
        email,
        first_name=None,
        last_name=None,
        *,
        force_subscribe=False,
        require_confirmation=True,
    ):
        path = f"subscribe/{list_id}"
        data = {
            "EMAIL": email,
            "FORCE_SUBSCRIBE": force_subscribe,
            "REQUIRE_CONFIRMATION": require_confirmation,
        }
        if first_name:
            data["MERGE_FIRST_NAME"] = first_name
        if last_name:
            data["MERGE_LAST_NAME"] = last_name
        return self.post(path, data)

    def get_lists_for_email(self, email):
        path = f"lists/{email}"
        return self.get(path)
