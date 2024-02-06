from django.conf import settings
from sqlalchemy.sql import delete, select, update

from .utils import LazyDB, skip_on_dry_run


class NalodeniDB(LazyDB):
    """
    Pomocná třída pro práci s databází Nalodění.
    """

    REFLECT_TABLES = [
        "nalodeni_appuser",
        "nalodeni_appuser_subscribed_newsletters",
        "nalodeni_appuser_tags",
        "nalodeni_userlog",
        "nalodeni_tag",
        "nalodeni_userform",
        "nalodeni_userform_skills",
        "nalodeni_userform_topics",
        "nalodeni_userskill",
        "nalodeni_usertopic",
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

    @property
    def appuser_tags(self):
        return self.metadata.tables["nalodeni_appuser_tags"]

    @property
    def tag(self):
        return self.metadata.tables["nalodeni_tag"]

    @property
    def userlog(self):
        return self.metadata.tables["nalodeni_userlog"]

    @property
    def userform(self):
        return self.metadata.tables["nalodeni_userform"]

    @property
    def userform_skills(self):
        return self.metadata.tables["nalodeni_userform_skills"]

    @property
    def userform_topics(self):
        return self.metadata.tables["nalodeni_userform_topics"]

    @property
    def userskill(self):
        return self.metadata.tables["nalodeni_userskill"]

    @property
    def usertopic(self):
        return self.metadata.tables["nalodeni_usertopic"]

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

    def select_users(self):
        statement = select(self.appuser)
        return self.fetchall_to_namespaces(statement)

    def select_users_with_sso_uid(self):
        statement = select(self.appuser).where(self.appuser.c.ssoUid != None)
        return self.fetchall_to_namespaces(statement)

    def select_user_by_id(self, id):
        statement = select(self.appuser).where(self.appuser.c.id == id)
        return self.fetchone_to_namespace(statement)

    def select_user_by_sso_uid(self, sso_uid):
        statement = select(self.appuser).where(self.appuser.c.ssoUid == sso_uid)
        return self.fetchone_to_namespace(statement)

    def select_user_skills(self, userform_id):
        statement = (
            select(self.userskill)
            .where(self.userform_skills.c.userform_id == userform_id)
            .select_from(
                self.userskill.outerjoin(
                    self.userform_skills,
                    self.userform_skills.c.userskill_id == self.userskill.c.id,
                )
            )
        )
        return self.fetchall_to_namespaces(statement)

    def select_user_topics(self, userform_id):
        statement = (
            select(self.usertopic)
            .where(self.userform_topics.c.userform_id == userform_id)
            .select_from(
                self.usertopic.outerjoin(
                    self.userform_topics,
                    self.userform_topics.c.usertopic_id == self.usertopic.c.id,
                )
            )
        )
        return self.fetchall_to_namespaces(statement)

    def select_user_tags(self, user_id):
        statement = (
            select(self.tag)
            .where(self.appuser_tags.c.appuser_id == user_id)
            .select_from(
                self.tag.outerjoin(
                    self.appuser_tags,
                    self.appuser_tags.c.tag_id == self.tag.c.id,
                )
            )
        )
        return self.fetchall_to_namespaces(statement)

    @skip_on_dry_run()
    def update_user(self, user_id, **values):
        statement = (
            update(self.appuser).where(self.appuser.c.id == user_id).values(**values)
        )
        self.execute(statement)

    @skip_on_dry_run()
    def update_octopus_id(self, user_id, octopus_id):
        self.update_user(user_id, octopus_id=octopus_id)

    @skip_on_dry_run()
    def delete_user(self, user_id):
        statement = delete(self.subscribed_newsletters).where(
            self.subscribed_newsletters.c.appuser_id == user_id
        )
        self.execute(statement)
        statement = delete(self.appuser_tags).where(
            self.appuser_tags.c.appuser_id == user_id
        )
        self.execute(statement)
        statement = delete(self.userlog).where(self.userlog.c.user_id == user_id)
        self.execute(statement)
        statement = delete(self.appuser).where(self.appuser.c.id == user_id)
        self.execute(statement)
