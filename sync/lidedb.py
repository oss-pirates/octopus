from datetime import date

from django.conf import settings
from sqlalchemy import MetaData, create_engine
from sqlalchemy.sql import select

from .utils import ExecuteMixin


class LideDB(ExecuteMixin):
    """
    Pomocná třída pro práci s databází lidé.
    """

    def __init__(self):
        if not settings.LIDE_DB_DSN:
            raise RuntimeError("V konfiguraci chybí LIDE_DB_DSN.")
        self.engine = create_engine(settings.LIDE_DB_DSN)
        self.metadata = MetaData()
        self.metadata.reflect(bind=self.engine)

    @staticmethod
    def is_verified(person):
        return person.ident_hash is not None

    @property
    def person(self):
        return self.metadata.tables["people_person"]

    @property
    def appuser(self):
        return self.metadata.tables["main_appuser"]

    @property
    def institution(self):
        return self.metadata.tables["people_institution"]

    @property
    def personprofile(self):
        return self.metadata.tables["people_personprofile"]

    def get_appuser_by_id(self, id):
        statement = select(self.appuser).where(self.appuser.c.id == id)
        return self.to_namespace(self.fetchone(statement))

    def get_person_by_sso_id(self, sso_id):
        statement = select(self.person).where(self.person.c.ssoUid == sso_id)
        return self.to_namespace(self.fetchone(statement))

    def get_verified_people(self):
        statement = select(self.person).where(
            self.person.c.ident_hash.is_not(None),
            self.person.c.ident_hash_rsa.is_not(None),
        )
        return [self.to_namespace(p) for p in self.fetchall(statement)]

    def get_all_people(self):
        statement = select(self.person)
        return [self.to_namespace(p) for p in self.fetchall(statement)]

    def get_people_with_recent_application(self):
        statement = select(self.person).where(
            self.person.c.ident_hash_rsa.is_(None),
            self.person.c.ident_hash_stamp.is_not(None),
            self.person.c.ident_hash_stamp >= date(2021, 1, 1),
        )
        return [self.to_namespace(p) for p in self.fetchall(statement)]

    def get_all_institutions(self):
        statement = select(self.institution)
        return [self.to_namespace(p) for p in self.fetchall(statement)]

    def get_all_personprofiles(self):
        statement = select(self.personprofile).order_by(self.personprofile.c.kind)
        return [self.to_namespace(p) for p in self.fetchall(statement)]
