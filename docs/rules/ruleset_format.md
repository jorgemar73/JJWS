# Rulesets: model, formats and workflow (Module 05)

Categories change between organisations (AJP, IBJJF, each federation) and can change without
notice, so rules are **data**, never code. A referee prepares or imports a ruleset per event,
the system validates it, an authorised person approves it, and every weigh-in records which
ruleset *version* decided the category.

## 1. Weight-class convention (confirmed by the federation)

A weight class covers `(lower, upper]`: **open below, closed above**.

| Class as written | Contains | Does not contain |
|---|---|---|
| 48.01 to 52.00 kg | 48.01 ... 52.00 | 48.00, 52.01 |

Classes are entered as an ascending list of **upper limits**; each lower bound is the previous
upper limit. Gaps and overlaps are therefore impossible. The last class may have no limit ("over X").
The comparison is exact (`Decimal`, no rounding): 52.004 belongs to the next class.

## 2. Object model

| Object | Meaning |
|---|---|
| `RuleSet` | organiser, version, source, unit, `age_basis`, categories, status |
| `Category` | sex, age range, belts, modality + its weight classes (`None`/empty = any) |
| `WeightClassLimit` | class name + inclusive upper limit (`None` = open-ended) |
| `AthleteProfile` | sex, birth date (hidden from `repr`), belt |
| `Classification` | category, class, bounds, margins to each limit, ruleset id and version |

`category_selection`: `AUTOMATIC` (one category per athlete; overlaps are errors) or `DECLARED` (the athlete names the
category at registration; overlaps allowed, e.g. Master also entering Adult). `age_basis` has **no default**: `BIRTH_YEAR` (competition year − birth year) or `EXACT`
(completed years). It differs between organisers; take it from the rulebook.

## 3. Lifecycle

`DRAFT` (editable) → validate → `approve_ruleset` → `APPROVED` (immutable; only approved rulesets
classify) → `ARCHIVED`. A change to an approved ruleset is a **new version**.
`content_hash()` is a SHA-256 of the rules content (excluding status and approval data), so the same
rules can be proven identical on every computer and in every audit record.

## 4. Validation (every problem is reported at once)

`MISSING_METADATA`, `UNSUPPORTED_UNIT`, `INVALID_DECIMALS_SETTING`, `NO_CATEGORIES`,
`DUPLICATE_CATEGORY_NAME`, `NO_WEIGHT_CLASSES`, `DUPLICATE_CLASS_NAME`, `INVALID_LIMIT`,
`LIMIT_TOO_MANY_DECIMALS`, `LIMITS_NOT_ASCENDING`, `OPEN_CLASS_NOT_LAST`, `INVALID_MINIMUM_WEIGHT`,
`INVALID_AGE_RANGE`, `INVALID_SEX`, `INVALID_MODALITY`, `OVERLAPPING_CATEGORIES`.
Messages in Spanish and English: `jjws.i18n.describe_issue`.

`OVERLAPPING_CATEGORIES` means some athlete could fit two categories (same or "any" sex, intersecting
ages, intersecting belts, compatible modality). The engine would refuse to choose
(`AmbiguousCategoryError`), so approval is blocked.

## 4b. Weigh-in against the declared class

`check_declared_class(category, declared_class, weight, unit, review_margin)` returns `WITHIN_DECLARED`,
`BELOW_DECLARED`, `OVER_NEEDS_REVIEW` (excess <= margin, referees decide) or `OVER_MOVE_UP`. See
`docs/weighin/near_limit_workflow.md`.

## 5. Engine failures (never guessed)

`RuleSetNotApprovedError`, `UnitMismatchError`, `MissingAthleteDataError` (lists the fields),
`NoMatchingCategoryError`, `AmbiguousCategoryError`, `UnknownCategoryError`, `NotEligibleForCategoryError`,
`WeightOutOfRangeError`, `UnknownWeightClassError`.

## 6. File formats

**JSON** (`schema_version` 1): decimals are strings, floats are rejected. See
`src/jjws/rules/rulesets/local_example.json` (marked `EXAMPLE_NOT_APPROVED`).

**CSV import** (what referees keep in spreadsheets): header row required, any column order.

| Column | Content |
|---|---|
| `category` | Category name, repeated on every row of that category |
| `sex` | `male`/`female` (also `m`, `f`, `masculino`, `femenino`); empty = any |
| `age_min`, `age_max` | Whole numbers; empty = no limit |
| `belts` | Names separated by `;` or `|`; empty = any belt |
| `modality` | `gi`, `no_gi` (also `nogi`, `no-gi`); empty = any |
| `class_name` | Weight class name |
| `upper_limit` | Inclusive upper limit, e.g. `52.00`; **empty on the last open class** |

Handled automatically: `,` `;` or tab separators, Excel's BOM, decimal comma (`52,50`) when the
separator is not a comma, blank lines. Template: `src/jjws/rules/rulesets/example_template.csv`
(illustrative values only: **not** an official table).
Errors name the CSV line. Format errors are currently in English only (pending translation).

## 7. What exists and what does not

| Done (tested) | Pending |
|---|---|
| Model, validator, engine, approval, JSON/CSV I/O, hash, ES/EN messages | Persistence in the database (Module 08): store each approved version + hash immutably |
| | Interface "import / enter rules" button (Module 07) and preview of the classification |
| | Official tables (to be supplied by the federation; verify source and permitted use) |

The "button" described by the referee workflow will call, in order: `read_ruleset_csv` →
`validate_ruleset` (show issues with `describe_issue`) → preview with `classify(allow_unapproved=True)` →
`approve_ruleset` → save (`save_ruleset` now, database later).

## 8. Two decimals and the scale

Limits use two decimals (`limit_decimals = 2`). The indicator also shows hundredths, but a 350 kg
C3-class cell supports about 0.1-0.2 kg per division (see `docs/hardware/load_cell_reference.md`),
so the last digit may fluctuate. The engine returns `margin_to_upper` / `margin_to_lower`
so the interface can warn "close to the limit" without the engine inventing a threshold.
