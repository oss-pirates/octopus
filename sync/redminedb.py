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
        "group_mappings",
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

    @property
    def group_mappings(self):
        return self.metadata.tables["group_mappings"]

    def select_users_with_sso_id(self):
        statement = select(
            self.users.c.id, self.users.c.login, self.users.c.sso_u_id
        ).where(self.users.c.type == "User", self.users.c.sso_u_id != None)
        return [self.to_namespace(i) for i in self.fetchall(statement)]

    def select_inactive_users_ids(self):
        statement = select(self.users.c.id).where(
            self.users.c.type == "User", self.users.c.status.in_((2, 3))
        )
        return [row[0] for row in self.fetchall(statement)]

    def select_groups(self):
        statement = select(self.users.c.id, self.users.c.lastname).where(
            self.users.c.type == "Group"
        )
        return [self.to_namespace(i) for i in self.fetchall(statement)]

    def select_group_mappings(self):
        statement = select(self.group_mappings)
        return [self.to_namespace(i) for i in self.fetchall(statement)]

    def select_groups_users(self):
        statement = select(self.groups_users)
        return [tuple(i) for i in self.fetchall(statement)]
