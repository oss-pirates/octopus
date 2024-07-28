from django.conf import settings
from sqlalchemy.sql import select

from .utils import LazyDB


class RedmineDB(LazyDB):
    """
    Pomocná třída pro práci s databází Redmine.
    """

    REFLECT_TABLES = [
        "users",
        "groups_users",
    ]

    def get_dsn(self):
        if not settings.REDMINE_DB_DSN:
            raise RuntimeError("V konfiguraci chybí REDMINE_DB_DSN.")
        return settings.REDMINE_DB_DSN

    @property
    def users(self):
        return self.metadata.tables["users"]

    @property
    def groups_users(self):
        return self.metadata.tables["groups_users"]

    def select_users_with_sso_id(self):
        statement = select(
            self.users.c.id, self.users.c.login, self.users.c.sso_u_id
        ).where(self.users.c.type == "User", self.users.c.sso_u_id != None)
        return [self.to_namespace(g) for g in self.fetchall(statement)]
