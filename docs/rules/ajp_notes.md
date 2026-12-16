# AJP: what is verified, what is missing

Retrieved 2026-12-04/05. **No AJP weight table is stored in this project yet.**

## Sources checked

| Source | Content | Usable for categories? |
|---|---|---|
| `ajp-rules-book.pdf` (uploaded by the owner, 36 pp., InDesign, Sept 2023) | Match rules: refereeing, scoring, advantages, faults, uniforms | **No.** It has no weight classes, age groups, belt levels or weigh-in procedure |
| ajptour.com "AJP Divisions" page | Gender, age group, belt levels, weight classes | Yes, but **published as images** (PNG/JPEG); not machine-readable |
| Event announcements (2020-2021) | Age cut-offs as years of birth | Context only, not authoritative |

## Facts confirmed from the sources

* Gender groups on the Divisions page: boys and girls under 16, men and women over 16.
* Age is expressed as **year of birth** in event announcements (e.g. "2003 and before = Adult" in a 2021
  event). Subtracting the event year gives Adult 18+, Juvenile 16-17, Master 1 30+, Master 2 36+ for those
  events, consistent with `AgeBasis.BIRTH_YEAR`. Cut-offs are printed per event: **confirm for the
  current year before loading**.
* Masters may also compete in Adult and the organisers merge or move categories when few athletes enter
  (moving up weight classes keeping the age group first). Categories therefore **overlap by design**:
  rulesets must use `CategorySelection.DECLARED` and the athlete's registration names the category.
* AJP raised its heaviest male class from 110 kg to 120 kg in 2019 (news item); the image table must be
  checked for the current value.
* The illegal-moves table in the rule book groups ages as 4-12, 13-15, 16-17 and adult/master, which is a
  different grouping from the weight divisions.

## What is needed to load AJP

Screenshots (or a PDF) of the **Age group**, **Belt levels** and **Weight classes** images on the AJP
Divisions page, for the gi and no-gi tables the competition uses. They are transcribed into the CSV
template (`docs/rules/ruleset_format.md`), validated by `validate_ruleset`, and a person approves the
result. A transcription is never trusted blindly: the verification step is the boundary test of
`docs/procedures/tournament_acceptance_checklist.md`.

## Update: how AJP shows athletes (owner's screenshots, 2026-12)

* An athlete profile shows name, nationality, **age** (not the birth date), belt level and rankings per division,
  named by **sex + age group + belt**, with the gi and no-gi rankings separate (for example "Women's Youth Blue" and
  "Women's Youth Blue NO-GI" for the 2025-2026 tour). So `modality` (`gi` / `no_gi`) must be part of a category.
* A 17-year-old appears in the **Youth** age group; the age-group boundaries still have to come from the official image.
* The screenshots show the personal data of a minor. **None of it is stored in this project**, in tests or in docs.
* The federation can search athletes on the AJP web application and enter the weight there, but the search is by
  first name or surname only and does not show age, category, weight class or belt (see
  `docs/weighin/operator_screen_requirements.md`).
