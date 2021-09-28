from django.conf import settings
from keycloak import KeycloakAdmin


class KeycloakAPI:
    """
    Pomocná třída pro práci s Keycloak REST API.
    """

    def __init__(self):
        self.realm_id = settings.KEYCLOAK_API_REALM.lower()
        self.api = KeycloakAdmin(
            server_url=settings.KEYCLOAK_API_URL,
            username=settings.KEYCLOAK_API_USER,
            password=settings.KEYCLOAK_API_PASS,
            realm_name=self.realm_id,
            user_realm_name=settings.KEYCLOAK_API_USER_REALM,
            verify=settings.KEYCLOAK_API_VERIFY,
            auto_refresh_token=["get", "put", "post", "delete"],
        )
        self.dry_run = not settings.ALLOW_CHANGES_IN_REMOTE_SYSTEMS

    def get_realm(self):
        for realm in self.api.get_realms():
            if realm["id"].lower() == self.realm_id:
                return realm
        raise ValueError("Realm not found!")

    def is_username_change_allowed(self):
        return self.get_realm()["editUsernameAllowed"]

    def update_username(self, user_id, username):
        if self.dry_run:
            return
        locked = not self.is_username_change_allowed()
        if locked:
            self.api.update_realm(self.realm_id, {"editUsernameAllowed": True})
        self.api.update_user(user_id, {"username": username.lower()})
        if locked:
            self.api.update_realm(self.realm_id, {"editUsernameAllowed": False})

    def select_user_by_username(self, username):
        users = self.api.get_users({"username": username.lower(), "exact": True})
        return users[0] if users else None

    def is_username_available(self, username):
        return self.select_user_by_username(username) is None
