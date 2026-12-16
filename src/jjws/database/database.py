"""SQLite engine and session setup (Module 08). NOT IMPLEMENTED YET.

Planned: ``create_db_engine(url)``, a session factory and a ``session_scope()`` context
manager that commits or rolls back.

Constraints:
    * The database file lives on the main computer's LOCAL disk; never on a network share.
    * ``PRAGMA foreign_keys=ON`` on every connection; consider WAL on the same host.
    * One session per request/thread; schema changes only through migrations (Alembic).
"""
