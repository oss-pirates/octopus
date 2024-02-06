import json

from django.conf import settings
from sqlalchemy.sql import delete, insert, select, update

from .utils import LazyDB, skip_on_dry_run


class CodiMDDB(LazyDB):
    """
    Pomocná třída pro práci s databází CodiMD.
    """

    REFLECT_TABLES = [
        "Users",
    ]

    def get_dsn(self):
        if not settings.CODIMD_DB_DSN:
            raise RuntimeError("V konfiguraci chybí CODIMD_DB_DSN.")
        return settings.CODIMD_DB_DSN

    @property
    def users(self):
        return self.metadata.tables["Users"]

    def select_users(self):
        statement = select(self.users)
        return [self.to_namespace(row) for row in self.fetchall(statement)]

    def select_user_by_id(self, user_id):
        statement = select(self.users).where(self.users.c.id == user_id)
        return self.to_namespace(self.fetchone(statement))

    @skip_on_dry_run()
    def update_user(self, user_id, **values):
        statement = (
            update(self.users).where(self.users.c.id == user_id).values(**values)
        )
        self.execute(statement)

    @skip_on_dry_run()
    def update_username(self, user_id, username):
        username = username.lower()
        user = self.select_user_by_id(user_id)
        profile = json.loads(user.profile)
        profile.update({"id": username, "username": username})
        self.update_user(user.id, profileid=username, profile=json.dumps(profile))
