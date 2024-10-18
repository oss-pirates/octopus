from types import SimpleNamespace

from django.conf import settings
from keycloak import KeycloakAdmin
from keycloak.exceptions import KeycloakGetError, raise_error_from_response
from keycloak.urls_patterns import URL_ADMIN_REALM

from .utils import DryRunMixin, skip_on_dry_run


class KeycloakAPI(DryRunMixin):
    """
    Pomocná třída pro práci s Keycloak REST API.
    """

    REALM_ID = settings.KEYCLOAK_API_REALM.lower()

    @property
    def api(self):
        if not hasattr(self, "_api"):
            user_realm_name = (
                settings.KEYCLOAK_API_USER_REALM.lower()
                if settings.KEYCLOAK_API_USER_REALM
                else None
            )
            self._api = KeycloakAdmin(
                server_url=settings.KEYCLOAK_API_URL,
                username=settings.KEYCLOAK_API_USER,
                password=settings.KEYCLOAK_API_PASS,
                realm_name=self.REALM_ID,
                user_realm_name=user_realm_name,
            )
        return self._api

    def get_realm(self):
        return self.api.get_realm(self.REALM_ID)

    def is_username_change_allowed(self):
        return self.get_realm()["editUsernameAllowed"]

    @skip_on_dry_run()
    def update_username(self, user_id, username):
        locked = not self.is_username_change_allowed()
        if locked:
            self.api.update_realm(self.REALM_ID, {"editUsernameAllowed": True})
        self.api.update_user(user_id, {"username": username.lower()})
        if locked:
            self.api.update_realm(self.REALM_ID, {"editUsernameAllowed": False})

    def select_user_by_id(self, user_id):
        return SimpleNamespace(**self.api.get_user(user_id))

    def select_user_by_username(self, username):
        users = self.api.get_users({"username": username.lower(), "exact": True})
        return SimpleNamespace(**users[0]) if users else None

    def select_user_by_email(self, email):
        users = self.api.get_users({"email": email, "exact": True})
        return SimpleNamespace(**users[0]) if users else None

    def is_username_available(self, username, current_user_id=None):
        user = self.select_user_by_username(username)
        if user is None:
            return True
        if current_user_id and user.id == current_user_id:
            return True
        return False

    def is_email_available(self, email):
        user = self.select_user_by_email(email)
        return user is None

    @skip_on_dry_run()
    def update_attributes(self, user_id, attributes):
        user = self.select_user_by_id(user_id)
        if not hasattr(user, "attributes"):
            user.attributes = {}
        for key, val in attributes.items():
            user.attributes[key] = [str(val)]
        self.api.update_user(
            user_id,
            {
                "username": user.username,
                "email": user.email,
                "firstName": getattr(user, "firstName", ""),
                "lastName": getattr(user, "lastName", ""),
                "attributes": user.attributes,
            },
        )

    @skip_on_dry_run()
    def update_email(self, user_id, email):
        self.api.update_user(user_id, {"email": email})

    @skip_on_dry_run()
    def update_name(self, user_id, first_name, last_name):
        self.api.update_user(user_id, {"firstName": first_name, "lastName": last_name})

    def select_group_by_id(self, group_id):
        return SimpleNamespace(**self.api.get_group(group_id))

    def select_group_by_name(self, name):
        try:
            group = self.api.get_group_by_path(f"/{name}")
        except KeycloakGetError:
            return None
        return SimpleNamespace(**group)

    @skip_on_dry_run()
    def create_group(self, octopus_id, name, title):
        self.api.create_group(
            {
                "name": name,
                "attributes": {"octopus_id": [str(octopus_id)], "title": [title]},
            }
        )

    @skip_on_dry_run()
    def update_group_name(self, group_id, name):
        self.api.update_group(group_id, {"name": name})

    @skip_on_dry_run()
    def add_group_user(self, group_id, user_id):
        self.api.group_user_add(user_id, group_id)

    @skip_on_dry_run()
    def remove_group_user(self, group_id, user_id):
        self.api.group_user_remove(user_id, group_id)

    @skip_on_dry_run()
    def update_group_attributes(self, group_id, attributes):
        group = self.select_group_by_id(group_id)
        if not hasattr(group, "attributes"):
            group.attributes = {}
        for key, val in attributes.items():
            group.attributes[key] = [str(val)]
        self.api.update_group(
            group_id, {"name": group.name, "attributes": group.attributes}
        )

    @skip_on_dry_run()
    def create_user(
        self,
        octopus_id,
        username,
        email,
        first_name,
        last_name,
        password,
        email_verified=False,
        enabled=True,
    ):
        return self.api.create_user(
            {
                "username": username,
                "email": email,
                "emailVerified": email_verified,
                "enabled": enabled,
                "firstName": first_name,
                "lastName": last_name,
                "attributes": {"octopus_id": [str(octopus_id)]},
                "credentials": [{"type": "password", "value": password}],
            }
        )

    @skip_on_dry_run()
    def update_email_verified(self, user_id, verified=True):
        self.api.update_user(user_id, {"emailVerified": verified})

    @skip_on_dry_run()
    def delete_user(self, user_id):
        self.api.delete_user(user_id)

    @skip_on_dry_run()
    def deactivate_user(self, user_id):
        self.api.update_user(user_id, {"enabled": False})

    @skip_on_dry_run()
    def activate_user(self, user_id):
        self.api.update_user(user_id, {"enabled": True})
