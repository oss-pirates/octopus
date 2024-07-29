import logging

from django.conf import settings
from redminelib import Redmine

from .utils import DryRunMixin, skip_on_dry_run

logger = logging.getLogger()


class RedmineAPI(DryRunMixin):
    """
    Pomocná třída pro práci s Redmine API.
    """

    @property
    def api(self):
        if not hasattr(self, "_api"):
            self._api = Redmine(settings.REDMINE_URL, key=settings.REDMINE_API_KEY)
        return self._api

    @skip_on_dry_run()
    def update_username(self, user_id, username):
        return self.api.user.update(user_id, login=username.lower())

    @skip_on_dry_run()
    def deactivate_user(self, user_id):
        return self.api.user.update(user_id, status=3)

    @skip_on_dry_run()
    def activate_user(self, user_id):
        return self.api.user.update(user_id, status=1)

    @skip_on_dry_run()
    def update_group_users(self, group_id, user_ids):
        return self.api.group.update(group_id, user_ids=user_ids)

    @skip_on_dry_run()
    def update_group_name(self, group_id, name):
        return self.api.group.update(group_id, name=name)

    @skip_on_dry_run()
    def create_group(self, name):
        return self.api.group.create(name=name)
