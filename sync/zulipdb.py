from django.conf import settings
from sqlalchemy import MetaData, create_engine
from sqlalchemy.sql import func, select, update

from .utils import ExecuteMixin, skip_on_dry_run


class ZulipDB(ExecuteMixin):
    OWNER = 100
    ADMIN = 200
    MODERATOR = 300
    MEMBER = 400
    GUEST = 600

    def __init__(self):
        self.engine = create_engine(settings.ZULIP_DB_DSN)
        self.realm_id = settings.ZULIP_REALM_ID
        self.metadata = MetaData()
        self.metadata.reflect(
            bind=self.engine,
            only=[
                "zerver_userprofile",
                "zerver_preregistrationuser",
                "zerver_message",
                "zerver_recipient",
                "zerver_subscription",
                "zerver_stream",
            ],
        )
        self.dry_run = not settings.ALLOW_CHANGES_IN_REMOTE_SYSTEMS

    @property
    def userprofile(self):
        return self.metadata.tables["zerver_userprofile"]

    @property
    def preregistration(self):
        return self.metadata.tables["zerver_preregistrationuser"]

    @property
    def message(self):
        return self.metadata.tables["zerver_message"]

    @property
    def recipient(self):
        return self.metadata.tables["zerver_recipient"]

    @property
    def subscription(self):
        return self.metadata.tables["zerver_subscription"]

    @property
    def stream(self):
        return self.metadata.tables["zerver_stream"]

    def select_users(self, with_message_count=False):
        if with_message_count:
            statement = (
                select(
                    self.userprofile.c.id,
                    self.userprofile.c.is_active,
                    self.userprofile.c.full_name,
                    self.userprofile.c.delivery_email,
                    self.userprofile.c.role,
                    self.userprofile.c.last_login,
                    func.count(self.message.c.id).label("message_count"),
                )
                .where(self.userprofile.c.realm_id == self.realm_id)
                .where(self.userprofile.c.is_bot == False)
                .outerjoin(self.message)
                .group_by(self.userprofile.c.id)
            )
        else:
            statement = (
                select(
                    self.userprofile.c.id,
                    self.userprofile.c.is_active,
                    self.userprofile.c.full_name,
                    self.userprofile.c.delivery_email,
                    self.userprofile.c.role,
                    self.userprofile.c.last_login,
                )
                .where(self.userprofile.c.realm_id == self.realm_id)
                .where(self.userprofile.c.is_bot == False)
            )
        return [self.to_namespace(u) for u in self.fetchall(statement)]

    def select_invites(self, email):
        statement = (
            select(self.preregistration.c.referred_by_id)
            .where(self.preregistration.c.email.ilike(email))
            .where(self.userprofile.c.realm_id == self.realm_id)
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

    def select_stream_names(self, user_id):
        statement = (
            select(self.stream.c.name)
            .select_from(self.subscription)
            .join(self.recipient)
            .outerjoin(self.stream)
            .where(self.subscription.c.user_profile_id == user_id)
            .where(self.subscription.c.active == True)
            .where(self.recipient.c.type == 2)
            .where(self.stream.c.deactivated == False)
        )
        return [row[0] for row in self.fetchall(statement)]
