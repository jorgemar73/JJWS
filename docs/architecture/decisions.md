# Architecture decisions

1. The main computer owns the authoritative SQLite database on its local disk.
2. Other computers communicate through an authenticated API; never share a live SQLite file over a network filesystem.
3. Offline clients use local queues/outboxes and UUID-based records.
4. Sync operations must be idempotent.
5. Official weigh-in records are auditable; corrections and voids require a reason.
6. Public display data must exclude identity-document numbers and other unnecessary personal data.
7. Rules are versioned and associated with each tournament.
8. Serial acquisition, protocol decoding, weighing policy and official weigh-in workflow remain separate components.
