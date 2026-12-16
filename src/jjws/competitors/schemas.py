"""Input/output validation schemas for competitors (Module 04). NOT IMPLEMENTED YET.

Responsibility:
    Validate data entering from forms or the API and shape data leaving it, separate from
    the internal model in ``models.py``.

Rules:
    * Strict lengths and character sets for names, team and registration code.
    * Identity-document fields accepted on input, never present in public output schemas.
    * Reject unknown fields instead of ignoring them.

Required tests (guide section 8): duplicate registration, missing photo, permitted search.
"""
