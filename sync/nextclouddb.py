from django.conf import settings
from sqlalchemy import MetaData, create_engine
from sqlalchemy.sql import delete, insert, select, update

from .utils import ExecuteMixin, skip_on_dry_run


class NextcloudDB(ExecuteMixin):
    """
    Pomocná třída pro práci s databází Nextcloud.
    """

    def __init__(self):
        if not settings.NEXTCLOUD_DB_DSN:
            raise RuntimeError("V konfiguraci chybí NEXTCLOUD_DB_DSN.")
        self.engine = create_engine(settings.NEXTCLOUD_DB_DSN)
        self.metadata = MetaData()
        self.metadata.reflect(
            bind=self.engine,
            only=[
                "oc_groups",
                "oc_group_user",
            ],
        )
        self.dry_run = not settings.ALLOW_CHANGES_IN_REMOTE_SYSTEMS

    @property
    def oc_groups(self):
        return self.metadata.tables["oc_groups"]

    @property
    def oc_group_user(self):
        return self.metadata.tables["oc_group_user"]

    def select_all_groups(self):
        statement = select(self.oc_groups)
        return [self.to_namespace(g) for g in self.fetchall(statement)]

    def select_all_group_members(self):
        statement = select(self.oc_group_user)
        return [self.to_namespace(row) for row in self.fetchall(statement)]

    @skip_on_dry_run
    def insert_group(self, gid, displayname):
        statement = insert(self.oc_groups).values(gid=gid, displayname=displayname)
        self.execute(statement)

    @skip_on_dry_run
    def update_group_name(self, gid, displayname):
        statement = (
            update(self.oc_groups)
            .where(self.oc_groups.c.gid == gid)
            .values(displayname=displayname)
        )
        self.execute(statement)

    @skip_on_dry_run
    def insert_group_user(self, gid, uid):
        statement = insert(self.oc_group_user).values(gid=gid, uid=uid)
        self.execute(statement)

    @skip_on_dry_run
    def delete_group_user(self, gid, uid):
        statement = delete(self.oc_group_user).where(
            self.oc_group_user.c.gid == gid, self.oc_group_user.c.uid == uid
        )
        self.execute(statement)
