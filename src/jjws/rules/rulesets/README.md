# Rulesets

Store versioned JSON rulesets here. Do not publish an official AJP/IBJJF ruleset unless its source, version, date and permitted use have been checked. The included JSON is an empty example, not an official ruleset.

## Fields confirmed by the federation

* `weigh_in_attire`: today athletes are weighed in shorts and T-shirt, **without the gi**.
  A ruleset must state this explicitly so a future change (weighing with gi) is a new ruleset
  version, not a code change.
* Weight unit: kilograms by default; pounds only if a specific rule requires them.

* A weight exactly equal to a limit belongs to the **lower** class: classes are `(lower, upper]`.
* Limits use two decimals.

Format, workflow and CSV columns: `docs/rules/ruleset_format.md`. Referee guide (Spanish):
`docs/procedures/guia_reglas_referee_es.md`. `example_template.csv` is an illustration, not an
official table. Still open: which regulation is loaded first and each organiser's age basis.
