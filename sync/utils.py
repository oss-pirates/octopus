import functools
import logging
import time
from types import SimpleNamespace

from django.conf import settings
from sqlalchemy import MetaData, create_engine

logger = logging.getLogger()


class DryRunMixin:
    """
    Mixin pro Dry run s dekorátorem `skip_on_dry_run`.
    """

    def __init__(self):
        self.dry_run = not settings.ALLOW_CHANGES_IN_REMOTE_SYSTEMS


class LazyDB(DryRunMixin):
    """
    Základ tříd pracujících s databázemi pomocí SQLAlchemy s lazy připojením a
    pomocnými funkcemi pro práci s DB.

    Ve zděděné tříde je třeba definovat `REFLECT_TABLES` a implementovat `get_dsn`.
    """

    def get_dsn(self):
        raise NotImplementedError()

    @property
    def engine(self):
        if not hasattr(self, "_engine"):
            self._engine = create_engine(self.get_dsn())
        return self._engine

    @property
    def metadata(self):
        if not hasattr(self, "_metadata"):
            self._metadata = MetaData()
            self._metadata.reflect(bind=self.engine, only=self.REFLECT_TABLES)
        return self._metadata

    def execute(self, statement, *args, **kwargs):
        with self.engine.connect() as conn:
            return conn.execute(statement, *args, **kwargs)

    def fetchall(self, statement, *args, **kwargs):
        with self.engine.connect() as conn:
            return conn.execute(statement, *args, **kwargs).fetchall()

    def fetchone(self, statement, *args, **kwargs):
        with self.engine.connect() as conn:
            return conn.execute(statement, *args, **kwargs).fetchone()

    def scalar_one(self, statement, *args, **kwargs):
        with self.engine.connect() as conn:
            return conn.execute(statement, *args, **kwargs).scalar_one()

    @staticmethod
    def to_namespace(row):
        return SimpleNamespace(**row._mapping) if row is not None else None

    def fetchall_to_namespaces(self, statement, *args, **kwargs):
        return [
            self.to_namespace(row) for row in self.fetchall(statement, *args, **kwargs)
        ]

    def fetchone_to_namespace(self, statement, *args, **kwargs):
        return self.to_namespace(self.fetchone(statement, *args, **kwargs))


class Timer:
    def __init__(self, printer=print):
        self.start = time.perf_counter()
        self.printer = printer

    def print_elapsed(self):
        elapsed = time.perf_counter() - self.start
        minutes, seconds = map(round, divmod(elapsed, 60))
        self.printer(f"\nelapsed: {minutes}m {seconds}s\n\n")


def skip_on_dry_run(return_value=True):
    def decorate(func):
        @functools.wraps(func)
        def wrapper(self, *args, **kwargs):
            if self.dry_run:
                logger.info(
                    "Dry run skip of method '%s.%s' | args: %s | kwargs: %s",
                    self.__class__.__name__,
                    func.__name__,
                    args,
                    kwargs,
                )
                return return_value
            return func(self, *args, **kwargs)

        return wrapper

    return decorate
