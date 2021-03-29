class ExecuteMixin:
    """
    Mixin do tříd pracujících s databázemi pomocí SQLAlchemy.
    """

    def fetchall(self, statement):
        with self.engine.connect() as conn:
            return conn.execute(statement).fetchall()

    def fetchone(self, statement):
        with self.engine.connect() as conn:
            return conn.execute(statement).fetchone()
