from django.conf import settings
from sqlalchemy import MetaData, create_engine
from sqlalchemy.sql import select, update

from .utils import ExecuteMixin, skip_on_dry_run


class ZulipDB(ExecuteMixin):
    OWNER = 100
    ADMIN = 200
    MODERATOR = 300
    MEMBER = 400
    GUEST = 600

    def __init__(self):
        self.engine = create_engine(settings.ZULIP_DB_DSN)
        self.metadata = MetaData()
        self.metadata.reflect(
            bind=self.engine,
            only=[
                "zerver_userprofile",
                "zerver_preregistrationuser",
            ],
        )
        self.dry_run = not settings.ALLOW_CHANGES_IN_REMOTE_SYSTEMS

    @property
    def userprofile(self):
        return self.metadata.tables["zerver_userprofile"]

    @property
    def preregistration(self):
        return self.metadata.tables["zerver_preregistrationuser"]

    def select_users(self):
        statement = select(
            self.userprofile.c.id,
            self.userprofile.c.is_active,
            self.userprofile.c.full_name,
            self.userprofile.c.delivery_email,
            self.userprofile.c.role,
            self.userprofile.c.last_login,
        ).where(self.userprofile.c.is_bot == False)
        return [self.to_namespace(u) for u in self.fetchall(statement)]

    def select_invites(self, email):
        statement = select(self.preregistration.c.referred_by_id).where(
            self.preregistration.c.email.ilike(email)
        )
        return [inv[0] for inv in self.fetchall(statement)]

    @skip_on_dry_run
    def update_delivery_email(self, user_id, email):
        statement = (
            update(self.userprofile)
            .where(self.userprofile.c.id == user_id)
            .values(delivery_email=email)
        )
        self.execute(statement)
