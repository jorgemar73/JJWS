# Operator screen requirements (Module 07)

The weigh-in referee has **no training in measurement assurance** and works fast. These requirements come
from the problems reported with the federation's current process, which uses the AJP web application directly.

## Problems reported with the current process

| Problem | Requirement in JJWS |
|---|---|
| Search is by first name or surname only; typing mistakes lose the athlete | `search_entries`: tolerant to accents, order and small typing errors; prefixes work while typing |
| The name on the ID differs from the name in the database | Search by **identity document or registration code first** (dots, dashes and spaces ignored); an identifier returns exactly one athlete |
| Homonyms are not told apart by category | Optional category / weight-class filters; results list the category and declared class |
| The referee cannot see whether the athlete is a minor, the category, the weight class or the belt | The athlete card shows them (below) |
| If overweight the referee just presses accept; the central referee and coaches place the athlete | `OVER_NEEDS_REVIEW` / `OVER_MOVE_UP` are explicit outcomes with the excess in grams; the decision and its author are recorded |
| No visible time limit | Countdown of the weigh-in window; closed window blocks new attempts |

## Athlete card (operator only)

Name, photo, team, belt, **age and minor flag**, declared category and weight class, guardian authorisation for this
tournament (received date or **MISSING**, which blocks the weigh-in), previous attempts of this tournament.

## Weigh-in panel

Large stable weight (captured automatically from the indicator's stable status), unit, declared class with its limits,
verdict message from `jjws.i18n.describe_verdict` (Spanish by default), excess in grams under 1 kg, window countdown,
one explicit confirm action, repeat attempt.

## Search results

Ranked list with category, declared class, belt, team and age (not the document number). Identifiers are never
shown in lists or written to logs.

## Public screen (separate, privacy first)

Default proposal: registration code or initials, category and weight class; **no photo and no full name for minors**
unless the signed authorisation explicitly covers publication (to be confirmed with the federation).

## Data source

AJP exposes athlete profiles with name, nationality, age and rankings by division such as "Women's Youth Blue" and a
separate "NO-GI" ranking. Whether the federation can export the registration list (CSV or Excel) is an open question:
registrations should be imported once and weighed locally, not looked up athlete by athlete on the AJP site.
