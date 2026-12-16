"""SQLite backup and restore (Module 12). NOT IMPLEMENTED YET.

Use SQLite's Online Backup API (``sqlite3.Connection.backup``), never a plain file copy of
a live database. Back up the database and the photo directory together, record checksums
and metadata, apply configurable retention and rehearse restoration.
"""
