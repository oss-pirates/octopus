import functools
import logging
import time
from types import SimpleNamespace

logger = logging.getLogger()


class ExecuteMixin:
    """
    Mixin do tříd pracujících s databázemi pomocí SQLAlchemy.
    """

    def execute(self, statement):
        with self.engine.connect() as conn:
            return conn.execute(statement)

    def fetchall(self, statement):
        with self.engine.connect() as conn:
            return conn.execute(statement).fetchall()

    def fetchone(self, statement):
        with self.engine.connect() as conn:
            return conn.execute(statement).fetchone()

    @staticmethod
    def to_namespace(row):
        return SimpleNamespace(**row._mapping) if row is not None else None


class Timer:
    def __init__(self, printer=print):
        self.start = time.perf_counter()
        self.printer = printer

    def print_elapsed(self):
        elapsed = time.perf_counter() - self.start
        minutes, seconds = map(round, divmod(elapsed, 60))
        self.printer(f"\nelapsed: {minutes}m {seconds}s\n\n")


def skip_on_dry_run(func):
    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
        if self.dry_run:
            logger.info(
                "Dry run skip of method '%s.%s'", self.__class__.__name__, func.__name__
            )
            return None
        return func(self, *args, **kwargs)

    return wrapper
