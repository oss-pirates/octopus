from django.conf import settings
from django.utils.timezone import now
from sqlalchemy import func
from sqlalchemy.sql import delete, insert, select, update

from .utils import LazyDB, skip_on_dry_run


class MailtrainDB(LazyDB):
    """
    Pomocná třída pro práci s databází Mailtrain.
    """

    REFLECT_TABLES = [
        "users",
        "namespaces",
        "shares_namespace",
        "shares_mosaico_template",
        "shares_send_configuration",
    ]

    USER_ROLE_NOBODY = "nobody"
    USER_ROLE_CAMPAIGNS_ADMIN = "campaignsAdminWithoutNamespace"
    DEFAULT_USER_NAMESPACE = 9

    def get_dsn(self):
        if not settings.MAILTRAIN_DB_DSN:
            raise RuntimeError("V konfiguraci chybí MAILTRAIN_DB_DSN.")
        return settings.MAILTRAIN_DB_DSN

    @property
    def users(self):
        return self.metadata.tables["users"]

    @property
    def namespaces(self):
        return self.metadata.tables["namespaces"]

    @property
    def shares_namespace(self):
        return self.metadata.tables["shares_namespace"]

    @property
    def shares_mosaico_template(self):
        return self.metadata.tables["shares_mosaico_template"]

    @property
    def shares_send_configuration(self):
        return self.metadata.tables["shares_send_configuration"]

    def select_user_by_id(self, user_id):
        statement = select(self.users).where(self.users.c.id == user_id)
        return self.to_namespace(self.fetchone(statement))

    def select_user_by_username(self, username):
        statement = select(self.users).where(self.users.c.username == username)
        return self.to_namespace(self.fetchone(statement))

    def select_users(self):
        statement = select(self.users)
        return [self.to_namespace(row) for row in self.fetchall(statement)]

    @skip_on_dry_run()
    def insert_users(self, username, email, name):
        last_id = self.execute(select(func.max(self.users.c.id))).scalar()
        data = {
            "id": last_id + 1,
            "username": username.lower(),
            "email": email,
            "name": name,
            "namespace": self.DEFAULT_USER_NAMESPACE,
            "role": self.USER_ROLE_NOBODY,
            "created": now(),
        }
        statement = insert(self.users).values(**data)
        self.execute(statement)

    def select_user_namespaces(self, user_id):
        statement = select(self.shares_namespace.c.entity).where(
            self.shares_namespace.c.user == user_id
        )
        return {row[0] for row in self.fetchall(statement)}

    def select_shares_mosaico_templates(self, user_id):
        statement = select(self.shares_mosaico_template).where(
            self.shares_mosaico_template.c.user == user_id,
            self.shares_mosaico_template.c.entity
            == settings.MAILTRAIN_MOSAICO_TEMPLATE_ID,
        )
        return self.to_namespace(self.fetchone(statement))

    def select_shares_send_configuration(self, user_id):
        statement = select(self.shares_send_configuration).where(
            self.shares_send_configuration.c.user == user_id,
            self.shares_send_configuration.c.entity
            == settings.MAILTRAIN_SEND_CONFIGURATION_ID,
        )
        return self.to_namespace(self.fetchone(statement))

    @skip_on_dry_run()
    def update_user(self, user_id, **values):
        statement = (
            update(self.users).where(self.users.c.id == user_id).values(**values)
        )
        self.execute(statement)

    @skip_on_dry_run()
    def update_username(self, user_id, username):
        self.update_user(user_id, username=username.lower())

    @skip_on_dry_run()
    def update_user_role(self, user_id, role):
        self.update_user(user_id, role=role)

    @skip_on_dry_run()
    def insert_shares_namespace(self, user_id, namespace_id):
        data = {
            "entity": namespace_id,
            "user": user_id,
            "role": "campaignsAdmin",
            "auto": 0,
        }
        statement = insert(self.shares_namespace).values(**data)
        self.execute(statement)

    @skip_on_dry_run()
    def insert_shares_mosaico_template(self, user_id):
        data = {
            "entity": settings.MAILTRAIN_MOSAICO_TEMPLATE_ID,
            "user": user_id,
            "role": "viewer",
            "auto": 0,
        }
        statement = insert(self.shares_mosaico_template).values(**data)
        self.execute(statement)

    @skip_on_dry_run()
    def insert_shares_send_configuration(self, user_id):
        data = {
            "entity": settings.MAILTRAIN_SEND_CONFIGURATION_ID,
            "user": user_id,
            "role": "campaignsCreator",
            "auto": 0,
        }
        statement = insert(self.shares_send_configuration).values(**data)
        self.execute(statement)

    @skip_on_dry_run()
    def delete_shares_namespace(self, user_id, namespace_id):
        statement = delete(self.shares_namespace).where(
            self.shares_namespace.c.user == user_id,
            self.shares_namespace.c.entity == namespace_id,
        )
        self.execute(statement)

    @skip_on_dry_run()
    def delete_shares_mosaico_template(self, user_id):
        statement = delete(self.shares_mosaico_template).where(
            self.shares_mosaico_template.c.user == user_id,
            self.shares_mosaico_template.c.entity
            == settings.MAILTRAIN_MOSAICO_TEMPLATE_ID,
        )
        self.execute(statement)

    @skip_on_dry_run()
    def delete_shares_send_configuration(self, user_id):
        statement = delete(self.shares_send_configuration).where(
            self.shares_send_configuration.c.user == user_id,
            self.shares_send_configuration.c.entity
            == settings.MAILTRAIN_SEND_CONFIGURATION_ID,
        )
        self.execute(statement)

    def select_namespaces(self):
        statement = select(self.namespaces).order_by(
            self.namespaces.c.namespace, self.namespaces.c.name
        )
        return [self.to_namespace(row) for row in self.fetchall(statement)]

    def select_namespace(self, namespace_id):
        statement = select(self.namespaces).where(self.namespaces.c.id == namespace_id)
        return self.to_namespace(self.fetchone(statement))
