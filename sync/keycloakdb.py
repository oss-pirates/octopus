from django.conf import settings
from sqlalchemy.sql import not_, select

from .utils import LazyDB


class KeycloakDB(LazyDB):
    """
    Pomocná třída pro práci s databází Keycloak.
    """

    REFLECT_TABLES = [
        "user_entity",
        "user_attribute",
        "keycloak_group",
        "group_attribute",
        "user_group_membership",
    ]

    REALM_ID = settings.KEYCLOAK_API_REALM.lower()

    def get_dsn(self):
        if not settings.KEYCLOAK_DB_DSN:
            raise RuntimeError("V konfiguraci chybí KEYCLOAK_DB_DSN.")
        return settings.KEYCLOAK_DB_DSN

    @property
    def user_entity(self):
        return self.metadata.tables["user_entity"]

    @property
    def user_attribute(self):
        return self.metadata.tables["user_attribute"]

    @property
    def keycloak_group(self):
        return self.metadata.tables["keycloak_group"]

    @property
    def group_attribute(self):
        return self.metadata.tables["group_attribute"]

    @property
    def user_group_membership(self):
        return self.metadata.tables["user_group_membership"]

    def select_user_by_username(self, username):
        statement = (
            select(self.user_entity)
            .where(self.user_entity.c.realm_id.ilike(self.REALM_ID))
            .where(self.user_entity.c.username == username)
        )
        return self.to_namespace(self.fetchone(statement))

    def select_user_by_id(self, id):
        statement = (
            select(self.user_entity)
            .where(self.user_entity.c.realm_id.ilike(self.REALM_ID))
            .where(self.user_entity.c.id == id)
        )
        return self.to_namespace(self.fetchone(statement))

    def select_user_by_email(self, email):
        statement = (
            select(self.user_entity)
            .where(self.user_entity.c.realm_id.ilike(self.REALM_ID))
            .where(self.user_entity.c.email.ilike(email))
        )
        return self.to_namespace(self.fetchone(statement))

    def select_forum_id(self, id):
        statement = (
            select(self.user_attribute)
            .where(self.user_attribute.c.user_id == id)
            .where(self.user_attribute.c.name == "forum_id")
        )
        result = self.to_namespace(self.fetchone(statement))
        return result.value if result else None

    def select_id_by_forum_id(self, forum_id):
        statement = (
            select(self.user_attribute)
            .where(self.user_attribute.c.value == str(forum_id))
            .where(self.user_attribute.c.name == "forum_id")
        )
        result = self.to_namespace(self.fetchone(statement))
        return result.user_id if result else None

    def select_registration_emails(self):
        statement = (
            select(self.user_entity.c.id, self.user_entity.c.email)
            .where(self.user_entity.c.realm_id.ilike(self.REALM_ID))
            .where(self.user_entity.c.email_verified == True)
        )
        return [tuple(u) for u in self.fetchall(statement)]

    def select_verified_users_without_octopus_id(self):
        ids_query = select(self.user_attribute.c.user_id).where(
            self.user_attribute.c.name.ilike("octopus_id")
        )
        statement = (
            select(self.user_entity)
            .where(self.user_entity.c.realm_id.ilike(self.REALM_ID))
            .where(self.user_entity.c.email_verified == True)
            .where(not_(self.user_entity.c.username.contains("@")))
            .where(self.user_entity.c.id.not_in(ids_query))
        )
        return [self.to_namespace(p) for p in self.fetchall(statement)]

    def select_users_without_octopus_id(self):
        ids_query = select(self.user_attribute.c.user_id).where(
            self.user_attribute.c.name.ilike("octopus_id")
        )
        statement = (
            select(self.user_entity)
            .where(self.user_entity.c.realm_id.ilike(self.REALM_ID))
            .where(self.user_entity.c.email != None)
            .where(not_(self.user_entity.c.username.contains("@")))
            .where(self.user_entity.c.id.not_in(ids_query))
        )
        return [self.to_namespace(p) for p in self.fetchall(statement)]

    def select_names(self):
        statement = select(
            self.user_entity.c.id,
            self.user_entity.c.first_name,
            self.user_entity.c.last_name,
        ).where(self.user_entity.c.realm_id.ilike(self.REALM_ID))
        return [tuple(u) for u in self.fetchall(statement)]

    def select_groups(self):
        statement = (
            select(
                self.keycloak_group.c.id,
                self.keycloak_group.c.name,
                self.group_attribute.c.value,
            )
            .where(
                self.keycloak_group.c.realm_id.ilike(self.REALM_ID),
                self.group_attribute.c.name == "octopus_id",
            )
            .select_from(
                self.keycloak_group.outerjoin(
                    self.group_attribute,
                    self.keycloak_group.c.id == self.group_attribute.c.group_id,
                )
            )
        )
        return [tuple(u) for u in self.fetchall(statement)]

    def select_groups_titles(self):
        statement = (
            select(
                self.keycloak_group.c.id,
                self.keycloak_group.c.name,
                self.group_attribute.c.value,
            )
            .where(
                self.keycloak_group.c.realm_id.ilike(self.REALM_ID),
                self.group_attribute.c.name == "title",
            )
            .select_from(
                self.keycloak_group.outerjoin(
                    self.group_attribute,
                    self.keycloak_group.c.id == self.group_attribute.c.group_id,
                )
            )
        )
        return [tuple(u) for u in self.fetchall(statement)]

    def select_group_memberships(self):
        statement = (
            select(
                self.group_attribute.c.value,
                self.user_group_membership.c.user_id,
            )
            .where(
                self.group_attribute.c.name == "octopus_id",
            )
            .select_from(
                self.user_group_membership.outerjoin(
                    self.group_attribute,
                    self.user_group_membership.c.group_id
                    == self.group_attribute.c.group_id,
                )
            )
        )
        return [tuple(u) for u in self.fetchall(statement)]
