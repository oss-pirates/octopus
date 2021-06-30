from django.conf import settings
from sqlalchemy import MetaData, create_engine
from sqlalchemy.sql import select

from .utils import ExecuteMixin


class ForumDB(ExecuteMixin):
    """
    Pomocná třída pro práci s databází fóra phpBB.
    """

    def __init__(self):
        if not settings.FORUM_DB_DSN:
            raise RuntimeError("V konfiguraci chybí FORUM_DB_DSN.")
        self.engine = create_engine(settings.FORUM_DB_DSN)
        self.metadata = MetaData()
        self.metadata.reflect(bind=self.engine)

    @property
    def phpbb_users(self):
        return self.metadata.tables["phpbb_users"]

    @property
    def phpbb_groups(self):
        return self.metadata.tables["phpbb_groups"]

    @property
    def phpbb_user_group(self):
        return self.metadata.tables["phpbb_user_group"]

    def get_user_by_id(self, id):
        statement = select(self.phpbb_users).where(self.phpbb_users.c.user_id == id)
        return self.to_namespace(self.fetchone(statement))

    def get_user_by_username(self, username):
        statement = select(self.phpbb_users).where(
            self.phpbb_users.c.username_clean == username
        )
        return self.to_namespace(self.fetchone(statement))

    def get_all_groups(self):
        statement = select(self.phpbb_groups)
        return [self.to_namespace(g) for g in self.fetchall(statement)]

    def get_group_members(self, group_id):
        statement = select(self.phpbb_user_group.c.user_id).where(
            self.phpbb_user_group.c.group_id == group_id,
            self.phpbb_user_group.c.user_pending == 0,
        )
        return [row[0] for row in self.fetchall(statement)]

    def get_user_groups(self, id):
        statement = select(self.phpbb_user_group.c.group_id).where(
            self.phpbb_user_group.c.user_id == id,
            self.phpbb_user_group.c.user_pending == 0,
        )
        return [row[0] for row in self.fetchall(statement)]
