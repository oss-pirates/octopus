from django.conf import settings
from sqlalchemy.sql import select

from .utils import LazyDB, skip_on_dry_run


class NalodeniDB(LazyDB):
    """
    Pomocná třída pro práci s databází Nalodění.
    """

    REFLECT_TABLES = [
        "nalodeni_appuser",
        "nalodeni_appuser_subscribed_newsletters",
    ]

    def get_dsn(self):
        if not settings.NALODENI_DB_DSN:
            raise RuntimeError("V konfiguraci chybí NALODENI_DB_DSN.")
        return settings.NALODENI_DB_DSN

    @property
    def appuser(self):
        return self.metadata.tables["nalodeni_appuser"]

    @property
    def subscribed_newsletters(self):
        return self.metadata.tables["nalodeni_appuser_subscribed_newsletters"]

    def select_subscriptions(self, newsletter_id):
        statement = (
            select(
                self.appuser.c.email_contact,
                self.appuser.c.email,
                self.appuser.c.first_name,
                self.appuser.c.last_name,
                self.subscribed_newsletters.c.newsletter_id,
            )
            .where(
                self.subscribed_newsletters.c.newsletter_id == newsletter_id,
                self.appuser.c.dc_stamp != None,
            )
            .select_from(
                self.subscribed_newsletters.outerjoin(
                    self.appuser,
                    self.appuser.c.id == self.subscribed_newsletters.c.appuser_id,
                )
            )
        )
        return [tuple(u) for u in self.fetchall(statement)]
