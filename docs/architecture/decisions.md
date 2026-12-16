# Architecture decisions

Each decision states what was decided and why. New decisions are appended, never rewritten.

1. The main computer owns the authoritative SQLite database on its local disk.
2. Other computers communicate through an authenticated API; never share a live SQLite file over a network filesystem.
3. Offline clients use local queues/outboxes and UUID-based records.
4. Sync operations must be idempotent.
5. Official weigh-in records are auditable; corrections and voids require a reason.
6. Public display data must exclude identity-document numbers and other unnecessary personal data.
7. Rules are versioned and associated with each tournament.
8. Serial acquisition, protocol decoding, weighing policy and official weigh-in workflow remain separate components.
9. **Weights are `Decimal`, never `float`.** Binary floating point cannot represent values like 75.1 exactly; official measurements must not be distorted.
10. **Strict decoding, preserved units.** The decoder accepts plain decimal notation only and keeps the unit token as sent. Conversion or acceptance of a unit is a *policy* decision (`weighing`), never a decoder side effect.
11. **Decoder never raises on bad content.** Corrupted bytes are discarded and counted (`DecoderStats`) so one bad byte cannot stop the reader loop; programming errors (wrong type) still raise.
12. **Refusals carry a reason.** `evaluate_reading` returns a `RejectionReason` so the operator screen can say "motion" or "overload".
13. **Single source of truth for configuration.** `config.load_settings()` builds one immutable `Settings`; `.env` is really loaded; invalid values fail at start-up with `ConfigurationError`. Serial defaults live only in `serial_config.py`.
14. **No unverified device is opened by default.** `JJWS_SERIAL_PORT` is empty until the adapter is verified.
15. **Data paths are absolute.** `JJWS_DATA_DIR` is resolved once, so starting JJWS from another folder cannot silently create a second database or scatter logs.
16. **Capture logs use UTC and a dedicated logger** so evidence is comparable across computers and the host application's logging is never reconfigured.
17. **Optional stability filter has no default thresholds.** Counts and tolerances must come from the organiser's policy.
18. **Quality gate:** `ruff check .`, `mypy` (strict) and `pytest` must pass before a module is considered done.
19. **Gross weight by default.** `G` is the weight type used by the federation; net weight appears after an accidental tare, so `N` is refused unless an event policy allows it explicitly.
20. **Kilograms by default**, units configurable per event policy. If a ruleset uses pounds, category limits and the unit policy must change together; conversion is explicit, never silent.
21. **Operator interface language:** Spanish by default, switchable to English (`JJWS_LANGUAGE`). Code, logs, docstrings and documentation stay in English. Operator text lives in catalogues keyed by stable identifiers (`jjws.i18n`) and a test enforces that every key exists in every language.
22. **Weigh-in attire (federation rule today):** shorts and T-shirt, without the gi. Stored as ruleset data (`weigh_in_attire`), never as an implicit assumption in code.
23. **Install the serial cable before the ONAC calibration/seal**, because opening the indicator afterwards may break the seal.
24. **Resolution is a property of the scale, not of the software.** The decoder keeps the digits the indicator sends; rules compare exact `Decimal` values without rounding. The verification interval `e` is read from the indicator, not assumed (see `docs/hardware/load_cell_reference.md`).
25. **Rules are data, loaded per organiser.** AJP, IBJJF and each federation publish different categories that can change without notice. Rulesets are versioned JSON (and CSV import) and never constants in code.
26. **Weight classes are `(lower, upper]`** (open below, closed above), confirmed by the federation (48.01-52.00 includes 52.00). They are entered as ascending upper limits, so gaps and overlaps cannot exist.
27. **Ambiguity is an error.** Overlapping categories block approval (`OVERLAPPING_CATEGORIES`); at run time the engine raises `AmbiguousCategoryError` rather than choosing one. Missing athlete data raises, never defaults.
28. **Approved rulesets are immutable.** Changes create a new version; `content_hash` (SHA-256 of the content, excluding status and approval data) proves two computers use identical rules. Each weigh-in will store ruleset id, version and hash.
29. **The age basis has no default** (`birth_year` or `exact`) because organisers differ; it is taken from the rulebook.
30. **Stability: the indicator's own stable status decides.** Referees record the weight as soon as the weight settles and release the athlete only when it is steady, so JJWS adds no extra consecutive-reading filter by default (`StabilityFilter` stays optional). Because the referees have no metrology training, the interface should capture the stable weight automatically, show the category and the margin to the nearest limit, and require one explicit confirmation.
31. **Windows is the deployment target; Linux Mint is the development machine.** Up to two weighing stations per tournament (`JJWS_STATION_ID`). The quality gate runs on both systems in CI (`.github/workflows/ci.yml`, not yet executed). `.gitattributes` fixes line endings to LF.
32. **The athlete declares a category; the engine verifies it.** Categories overlap by design in AJP (a Master may also enter Adult), so rulesets carry `category_selection`: `AUTOMATIC` (categories must not overlap; overlap blocks approval) or `DECLARED` (overlap is legitimate; the registration names the category and the engine checks eligibility, `NotEligibleForCategoryError` otherwise).
33. **Weigh-in is judged against the declared weight class**, not the class the weight falls into (`check_declared_class`). Up to `review_margin` over the limit is a referee decision; beyond it the athlete moves up automatically.
34. **The review margin has no default.** "Grams" versus "kilograms" is the federation's own distinction without a number; it is an event setting entered by the organiser.
35. **Human overrides are recorded.** Keeping an athlete above the limit, or allowing a new attempt, is a `RefereeDecision` with identity and reason; every attempt is immutable (see `docs/weighin/near_limit_workflow.md`).
36. **One computer per weighing station, at most two.** One of them also acts as the main node (authoritative database, ADR 1-3); the other keeps a local outbox and synchronises through the authenticated API. Before weighing starts, every station checks that its approved ruleset `content_hash` equals the main node's and refuses to weigh on a mismatch.
37. **Minors.** Registration records the guardian authorisation date; a minor (or an athlete of unknown age) without it is blocked at the weigh-in. Age of majority is 18 in *completed* years, independent of the federation's birth-year basis. Birth date and guardian name are excluded from `repr`. The public display must not show photos or full names of minors unless the authorisation explicitly covers it (to be confirmed).
38. **AJP data enters as data, from a source the organiser can verify.** The official tables are images; they are transcribed, validated and approved by a person, and the source is stored with the ruleset.
39. **Supersedes 33-34.** The boundary between "a few grams" and "kilograms" is `move_up_threshold` (default 1.00 kg, `JJWS_MOVE_UP_THRESHOLD`): excess at or above it moves the athlete up automatically; below it the referees decide with the coaches, according to the brackets. No "few grams" number exists and none is invented.
40. **A lighter athlete stays in the registered class.** The competitor chooses the class; nobody is moved down. Only being over the limit has consequences. The `BELOW_DECLARED` verdict was removed.
41. **Weigh-in window.** One period for all weigh-ins (`WeighInWindow`, `[opens, closes)`, timezone-aware). Unlimited attempts inside it; an athlete still over the limit when it closes does not compete. Only the head referee may extend it, as an audited event with a reason.
42. **Stations may work offline** (supersedes the "check before weighing" part of 36). Each station keeps the approved ruleset and registrations locally plus an outbox. Concurrent attempts for the same athlete are all kept and flagged for human review; a ruleset-hash mismatch is detected on synchronisation and flags the affected records; clock differences are shown at start-up.
43. **Search by identifier first, then tolerant name search.** An exact document number or registration code returns one athlete; names ignore accents, case and word order and tolerate small typing errors; filters by category and weight class separate homonyms. Identifiers are never logged or displayed in result lists.
44. **The operator sees the athlete's context** (minor flag, category, weight class, belt, guardian authorisation, previous attempts). The current federation process lacks this, which is the main motivation for JJWS.
45. **Guardian authorisation is per tournament.** Every minor delivers a signed authorisation from parents or legal guardian before each competition; it lives on the `Registration`, not on the person.
