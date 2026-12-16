# Coding standards (Clean Code applied to JJWS)

JJWS produces records that can decide a competitor's category, so clarity beats cleverness.

## 1. Principles and how they appear in the code

| Principle | Rule in this project | Example |
|---|---|---|
| Meaningful names | Name by *meaning*, not type; no abbreviations except domain terms (`kg`, `CR`). | `bytes_discarded`, `read_burst`, `RejectionReason.MOTION` |
| Small functions | One reason to change, one level of abstraction, ideally < 25 lines. | `decode_frame` only decodes; `feed` only buffers |
| Single responsibility per module | Serial ≠ protocol ≠ policy ≠ workflow (ADR 8). | `serial_connection` never interprets weights |
| No magic numbers | Every protocol number has a named constant with its source. | `FRAME_LENGTH`, `WEIGHT_SLICE` |
| DRY / one source of truth | A fact is defined once and imported. | serial defaults only in `serial_config.py` |
| Fail loudly, fail early | Validate at the boundary; unknown → refuse, never guess. | unknown unit raises `UnsupportedUnitError` |
| Make illegal states hard | Immutable value objects, exact types. | `WeightFrame` is `frozen`, weight is `Decimal` |
| Separate policy from mechanism | Decoder decides *structure*; weighing decides *eligibility*. | ADR 10 |
| Side effects at the edges | Pure logic in the core; I/O (ports, files, env) injected. | `monitor(serial_factory=...)`, `load_settings(env=...)` |

## 2. Documentation

* **Every module** starts with a docstring: *responsibility*, what it deliberately does **not**
  do, and constraints. Unimplemented modules say `NOT IMPLEMENTED YET` and list planned API,
  rules and required tests (taken from the Master Technical Development Guide).
* **Every public function/class** has a Google-style docstring (`Args`, `Returns`, `Raises`).
  Enforced by `ruff` (rules `D`, convention `google`).
* **Comments explain *why*, never *what*.** If a comment restates the code, rename instead.
  Good: `# pyserial flushes the input buffer when it opens the port`.
* **Cite the source** of every device fact (manual page) and mark it *documented* vs *verified*.
* Decisions go to `docs/architecture/decisions.md`; protocol facts to `docs/protocol/`.

## 3. Types and errors

* Full type hints; `mypy --strict` must pass.
* Domain errors subclass a built-in (`FrameDecodeError(ValueError)`,
  `ConfigurationError(ValueError)`) so callers can catch narrowly.
* Never use bare `except:`. Catch the narrowest exception and re-raise with `from`.
* Programming errors (wrong argument type) raise; bad *external data* is handled and counted.

## 4. Domain rules that must never be broken

1. Money-like exactness: weights are `Decimal`, stored with their unit.
2. Never convert or accept a unit silently.
3. Only the indicator's **stable** status can lead to a confirmation.
4. Timestamps are UTC internally; local time only for display.
5. No personal data (documents, birth dates, photos) in logs, exceptions, repr or public output.
6. No secrets in source code, logs or the repository.

## 5. Tests

* One behaviour per test; the name is a sentence: `test_motion_restarts_the_count`.
* Arrange-Act-Assert; no logic or loops inside assertions.
* Each bug fix starts with a failing test that reproduces it.
* Property-style tests (seeded random) for parsers; boundary tests for rules.
* Simulated data proves logic, **not** hardware: real captures are required (P-10).
* Layout: `unit/` isolated, `integration/` components together, `system/` full workflow,
  `acceptance/` real indicator (opt-in via `JJWS_HARDWARE_TESTS=1`).

## 6. Daily commands

```bash
ruff check . && ruff format --check .   # style and docstrings
mypy                                    # strict typing
pytest                                  # all automatic tests
pytest -m integration                   # only integration tests
JJWS_HARDWARE_TESTS=1 pytest tests/acceptance -m hardware -s   # real indicator
```

## 7. Definition of Done for a module

1. Code with docstrings, types, no magic numbers.
2. Unit + integration tests for every rule in the guide's section for that module.
3. `ruff`, `mypy`, `pytest` green on Python 3.10 and the newest supported version.
4. Docs updated (README status table, ADRs, protocol or procedure notes).
5. Acceptance criteria of the guide met; next module does not start before this.

## 8. How to study a file line by line

1. Read the module docstring: what is its job and what is it *not* allowed to do?
2. List the public names (no leading underscore) and read their docstrings.
3. Read the matching tests *first*; they show intended behaviour with examples.
4. Read the code top-down, naming each block's purpose in one sentence.
5. Change one thing and predict which test fails; run it to check your prediction.
