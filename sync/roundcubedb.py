from django.conf import settings
from django.utils.timezone import now
from sqlalchemy.sql import insert, select, update

from .utils import LazyDB, skip_on_dry_run


class RoundcubeDB(LazyDB):
    """
    Pomocná třída pro práci s databází Roundcube.
    """

    REFLECT_TABLES = [
        "contacts",
    ]

    GAL_USER_ID = 3

    def get_dsn(self):
        if not settings.ROUNDCUBE_DB_DSN:
            raise RuntimeError("V konfiguraci chybí ROUNDCUBE_DB_DSN.")
        return settings.ROUNDCUBE_DB_DSN

    @property
    def contacts(self):
        return self.metadata.tables["contacts"]

    def select_contacts(self, user_id):
        statement = select(self.contacts).where(self.contacts.c.user_id == user_id)
        return [self.to_namespace(row) for row in self.fetchall(statement)]

    @skip_on_dry_run()
    def insert_contact(
        self, user_id, email, name, first_name="", last_name="", vcard="", words=""
    ):
        data = {
            "user_id": user_id,
            "email": email,
            "name": name,
            "firstname": first_name,
            "surname": last_name,
            "vcard": vcard,
            "words": words,
        }
        statement = insert(self.contacts).values(**data)
        self.execute(statement)

    @skip_on_dry_run()
    def update_contact(self, contact_id, **values):
        statement = (
            update(self.contacts)
            .where(self.contacts.c.contact_id == contact_id)
            .values(changed=now(), **values)
        )
        self.execute(statement)
