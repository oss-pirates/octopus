from django.conf import settings
from sqlalchemy import MetaData, create_engine
from sqlalchemy.sql import select

from .utils import ExecuteMixin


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
