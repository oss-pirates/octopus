from django.conf import settings
from sqlalchemy.sql import func, select, update

from .utils import LazyDB, skip_on_dry_run


class ZulipDB(LazyDB):
    """
    Pomocná třída pro práci s databází Zulip.
    """

    REFLECT_TABLES = [
        "zerver_useractivity",
        "zerver_userprofile",
        "zerver_preregistrationuser",
        "zerver_message",
        "zerver_recipient",
        "zerver_subscription",
        "zerver_stream",
    ]

    OWNER = 100
    ADMIN = 200
    MODERATOR = 300
    MEMBER = 400
    GUEST = 600

    REALM_ID = settings.ZULIP_REALM_ID

    def get_dsn(self):
        if not settings.ZULIP_DB_DSN:
            raise RuntimeError("V konfiguraci chybí ZULIP_DB_DSN.")
        return settings.ZULIP_DB_DSN

    @property
    def useractivity(self):
        return self.metadata.tables["zerver_useractivity"]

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
                    func.max(self.useractivity.c.last_visit).label("last_activity"),
                    func.count(self.message.c.id).label("message_count"),
                )
                .where(self.userprofile.c.realm_id == self.REALM_ID)
                .where(self.userprofile.c.is_bot == False)
                .outerjoin(self.message)
                .outerjoin(self.useractivity)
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
                    func.max(self.useractivity.c.last_visit).label("last_activity"),
                )
                .where(self.userprofile.c.realm_id == self.REALM_ID)
                .where(self.userprofile.c.is_bot == False)
                .outerjoin(self.useractivity)
                .group_by(self.userprofile.c.id)
            )
        return [self.to_namespace(u) for u in self.fetchall(statement)]

    def select_invites(self, email):
        statement = (
            select(self.preregistration.c.referred_by_id)
            .where(self.preregistration.c.email.ilike(email))
            .where(self.userprofile.c.realm_id == self.REALM_ID)
        )
        return [inv[0] for inv in self.fetchall(statement)]

    @skip_on_dry_run()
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
