"""Official weigh-in workflow (Module 06). NOT IMPLEMENTED YET.

Responsibility:
    Orchestrate competitor, tournament, eligible reading, rules and creation of an
    immutable weigh-in record (UUID, competitor, tournament, value, unit, status, UTC
    timestamp, operator, station, device, ruleset version).

Constraints:
    * A malformed frame or a moving/overloaded reading can never create a record.
    * Retrying the same confirmation must not create a duplicate (idempotency by UUID).
    * Corrections and voids add a new event with a reason; history is never overwritten.
"""
