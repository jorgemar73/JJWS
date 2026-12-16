"""SQLAlchemy models (Module 08). NOT IMPLEMENTED YET.

Tables (guide section 12): tournaments, competitors, registrations, divisions, rulesets,
weigh_ins, users, audit_events, devices, sync_events, attachments.

Conventions: UUID primary keys (records may be created offline); UTC timestamps; foreign
keys and unique constraints; weights stored as exact decimals (e.g. ``Numeric``) together
with their unit, never as binary floating point; password hashes only, never passwords.
"""
