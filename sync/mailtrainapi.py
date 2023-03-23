from urllib.parse import urljoin

import requests
from django.conf import settings

from .utils import skip_on_dry_run


class MailtrainAPI:
    """
    Pomocná třída pro práci s Mailtrain REST API.
    """

    def __init__(self):
        self.api_url = settings.MAILTRAIN_API_URL
        self.session = requests.Session()
        self.session.headers.update({"access-token": settings.MAILTRAIN_API_TOKEN})
        self.dry_run = not settings.ALLOW_CHANGES_IN_REMOTE_SYSTEMS

    def get(self, path):
        url = urljoin(self.api_url, path)
        response = self.session.get(url)
        response.raise_for_status()
        return response.json()

    @skip_on_dry_run
    def rebuild_permissions(self):
        return self.get("rebuild-permissions")
