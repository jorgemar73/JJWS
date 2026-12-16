# Weigh-in workflow: declared class, referee decision, window (design for Module 06)

Source: federation practice described by the project owner (2026-12). **Design only**: the pure
functions exist (`rules.weigh_in_verdict`, `weighin.window`, `competitors.search`); the workflow,
persistence and synchronisation do not.

## 1. What is compared

The athlete **chooses** a category and weight class at registration (`Registration`). At the scale the
confirmed weight is compared with that *declared* class.

| Verdict | Condition | Who decides |
|---|---|---|
| `WITHIN_DECLARED` | At or below the declared upper limit, **including lighter athletes** | nobody: the athlete stays in the registered class |
| `OVER_NEEDS_REVIEW` | Over the limit by less than `move_up_threshold` ("a few grams") | **referees with the coaches**, looking at the brackets so that everybody can fight |
| `OVER_MOVE_UP` | Over by `move_up_threshold` or more ("kilograms") | automatic: next class |

* `move_up_threshold` is an event setting (`JJWS_MOVE_UP_THRESHOLD`, default 1.00 kg). The federation
  gave "kilograms" as the point of automatic move up; "a few grams" has **no number**: it is a human
  judgement and the software must not invent one.
* A **lighter** athlete is never moved down: the competitor chooses the class, and nobody may enter a
  57 kg athlete in a 50 kg class (that is the *over* case). If nobody is in the class or above, the athlete does
  not compete; that is bracket logic, outside this project.
* `OVER_MOVE_UP` with no class above (`actual_class is None`) goes to the referees.

## 2. Weigh-in window and attempts

* The federation sets **one period for all weigh-ins** (`WeighInWindow`, interval `[opens, closes)`).
* Inside it an athlete may be weighed **as many times as needed**: an overweight athlete can exercise to lose
  water weight and return until the window closes. There is no attempt limit, only the window.
* When the window closes, an athlete still over the limit **does not compete**. Only the head referee may
  extend the window (`extended_to`), recorded as an audit event with a reason.
* Every attempt is an immutable record: UUID, registration, weight, unit, verdict, ruleset id/version/hash, station
  id, UTC time, operator. A **RefereeDecision** (`KEEP_IN_CLASS`, `MOVE_UP`, `ALLOW_NEW_ATTEMPT`) is a new event with
  mandatory reason and referee identity. Keeping an athlete above the limit is a human override and is always auditable.
* Official result = the last attempt that ended `WITHIN_DECLARED`, or a recorded decision. Earlier attempts stay visible.
* The screen shows the remaining time of the window; after closing it refuses new attempts.

## 3. Two stations, possibly without network

One computer per station (at most two). Station 2 **may work without network** to station 1, so:

* each station has the approved ruleset and the registrations locally, and an outbox of unsent records;
* records carry UUID, station id, UTC time and ruleset hash; synchronisation is idempotent (ADR 3-4);
* the same athlete weighed at both stations while disconnected produces **two attempts, both kept**. They are
  flagged "concurrent attempts" for a person to review; the system never silently drops one;
* the window is judged with the station's own clock while offline, and the main node's clock once connected. Station
  clocks are compared at start-up and a difference is shown; records made offline are flagged until reconciled;
* a ruleset hash different from the main node's is detected on synchronisation and the affected records are flagged.

## 4. States (extends `weighin/state_machine.py`)

`IDLE → COMPETITOR_SELECTED → WAITING_FOR_STABLE_WEIGHT → READY_FOR_OPERATOR_CONFIRMATION →`
`ACCEPTED | NEEDS_REFEREE_DECISION | MOVED_UP`. `NEEDS_REFEREE_DECISION → ACCEPTED | MOVED_UP | COMPETITOR_SELECTED`
(new attempt, only while the window is open). A minor without a guardian authorisation for **this tournament**
cannot leave `COMPETITOR_SELECTED`.

## 5. After the weigh-in

AJP's rule book (art. 8.2.5): after weigh-in the Uniform Inspector checks for skin conditions. This is a separate check.
