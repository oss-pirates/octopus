import time
from types import SimpleNamespace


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
        self.start = time.time()
        self.printer = printer

    def print_elapsed(self):
        elapsed = time.time() - self.start
        minutes, seconds = map(round, divmod(elapsed, 60))
        self.printer(f"\nelapsed: {minutes}m {seconds}s\n\n")
