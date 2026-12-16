"""Audit event service (Module 06). NOT IMPLEMENTED YET.

Responsibility:
    Record actor, UTC timestamp, action, reason and references for confirmations,
    corrections, voids, exports and administrative actions.

Rules:
    * Append-only: audit rows are never updated or deleted by the application.
    * Corrections and voids require a non-empty reason and an authorised role.
    * Audit text must not contain identity-document numbers.
"""
