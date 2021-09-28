from django.conf import settings
from sqlalchemy import MetaData, create_engine
from sqlalchemy.sql import select, update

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
        self.metadata.reflect(
            bind=self.engine, only=["phpbb_users", "phpbb_groups", "phpbb_user_group"]
        )
        self.dry_run = not settings.ALLOW_CHANGES_IN_REMOTE_SYSTEMS

    @property
    def phpbb_users(self):
        return self.metadata.tables["phpbb_users"]

    @property
    def phpbb_groups(self):
        return self.metadata.tables["phpbb_groups"]

    @property
    def phpbb_user_group(self):
        return self.metadata.tables["phpbb_user_group"]

    def select_user_by_id(self, user_id):
        statement = select(self.phpbb_users).where(
            self.phpbb_users.c.user_id == user_id
        )
        return self.to_namespace(self.fetchone(statement))

    def select_user_by_username(self, username):
        statement = select(self.phpbb_users).where(
            self.phpbb_users.c.username_clean == username
        )
        return self.to_namespace(self.fetchone(statement))

    def select_all_groups(self):
        statement = select(self.phpbb_groups)
        return [self.to_namespace(g) for g in self.fetchall(statement)]

    def select_group_members(self, group_id):
        statement = select(self.phpbb_user_group.c.user_id).where(
            self.phpbb_user_group.c.group_id == group_id,
            self.phpbb_user_group.c.user_pending == 0,
        )
        return [row[0] for row in self.fetchall(statement)]

    def select_user_groups(self, user_id):
        statement = select(self.phpbb_user_group.c.group_id).where(
            self.phpbb_user_group.c.user_id == user_id,
            self.phpbb_user_group.c.user_pending == 0,
        )
        return [row[0] for row in self.fetchall(statement)]

    def is_username_available(self, username):
        return self.select_user_by_username(username.lower()) is None

    def update_username(self, user_id, username):
        if self.dry_run:
            return
        statement = (
            update(self.phpbb_users)
            .where(self.phpbb_users.c.user_id == user_id)
            .values(username=username, username_clean=username.lower())
        )
        return self.execute(statement)

    def select_registration_emails(self):
        statement = select(self.phpbb_users.c.user_id, self.phpbb_users.c.user_email)
        return self.fetchall(statement)

    def update_email(self, user_id, email):
        if self.dry_run:
            return
        statement = (
            update(self.phpbb_users)
            .where(self.phpbb_users.c.user_id == user_id)
            .values(user_email=email)
        )
        return self.execute(statement)

    def select_passwords(self):
        statement = select(self.phpbb_users.c.user_id, self.phpbb_users.c.user_password)
        return self.fetchall(statement)

    def update_password(self, user_id, password):
        if self.dry_run:
            return
        statement = (
            update(self.phpbb_users)
            .where(self.phpbb_users.c.user_id == user_id)
            .values(user_password=password)
        )
        return self.execute(statement)
