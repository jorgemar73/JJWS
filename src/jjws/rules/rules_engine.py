"""Competition rules engine (Module 05): which category and weight class does a weight fall in?

Pure functions, no I/O. Constraints:

* Only an ``APPROVED`` ruleset classifies (``allow_unapproved=True`` exists solely for previews).
* The weight must already be in the ruleset's unit; nothing is converted or rounded here.
* Comparison is exact on ``Decimal``: with limits ``(48.00, 52.00]``, 52.00 is the upper class
  of the first band and 52.01 belongs to the next.
* If athlete data needed by the ruleset is missing, the engine raises instead of guessing.
* Athletes may be eligible for several categories (a Master can also enter Adult). The category
  declared at registration is passed as ``category_name``; the engine verifies eligibility.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from jjws.rules.models import AgeBasis, Category, RuleSet, RuleSetStatus, WeightBand


class RulesEngineError(Exception):
    """Base class of every classification failure."""


class RuleSetNotApprovedError(RulesEngineError):
    """The ruleset is not approved, so it cannot decide an official category."""


class UnitMismatchError(RulesEngineError):
    """The weight unit differs from the ruleset unit."""


class MissingAthleteDataError(RulesEngineError):
    """Athlete data required by the ruleset is absent.

    Attributes:
        missing: Names of the missing fields (``sex``, ``birth_date``, ``belt``, ``modality``).
    """

    def __init__(self, missing: tuple[str, ...]) -> None:
        """Remember which fields are missing."""
        super().__init__(f"Missing athlete data: {', '.join(missing)}")
        self.missing = missing


class UnknownCategoryError(RulesEngineError):
    """The declared category name does not exist in the ruleset."""


class NotEligibleForCategoryError(RulesEngineError):
    """The athlete does not meet the requirements of the declared category."""


class NoMatchingCategoryError(RulesEngineError):
    """No category of the ruleset fits the athlete."""


class AmbiguousCategoryError(RulesEngineError):
    """Several categories fit the athlete: the ruleset is inconsistent."""


class WeightOutOfRangeError(RulesEngineError):
    """The weight is at or below the category minimum, or above its last closed class."""


@dataclass(frozen=True, slots=True)
class AthleteProfile:
    """The athlete attributes used to choose a category.

    Attributes:
        sex: ``"male"`` / ``"female"``.
        birth_date: Date of birth (excluded from ``repr`` to keep personal data out of logs).
        belt: Belt name, compared case-insensitively.
    """

    sex: str | None = None
    birth_date: date | None = field(default=None, repr=False)
    belt: str | None = None


@dataclass(frozen=True, slots=True)
class Classification:
    """Result of classifying one weight, with everything needed for the audit record.

    ``margin_to_upper`` / ``margin_to_lower`` let the interface warn when the weight is close
    to a limit without the engine inventing a threshold.
    """

    ruleset_id: str
    ruleset_version: str
    category_name: str
    class_name: str
    weight: Decimal
    unit: str
    lower_exclusive: Decimal
    upper_inclusive: Decimal | None
    margin_to_upper: Decimal | None
    margin_to_lower: Decimal


def calculate_age(birth_date: date, reference_date: date, basis: AgeBasis) -> int:
    """Return the athlete's age on ``reference_date`` using the ruleset's basis.

    ``EXACT`` counts completed years (a 29 February birthday is reached on 1 March in
    non-leap years). ``BIRTH_YEAR`` is simply the difference of years.
    """
    years = reference_date.year - birth_date.year
    if basis is AgeBasis.EXACT and (reference_date.month, reference_date.day) < (
        birth_date.month,
        birth_date.day,
    ):
        years -= 1
    return years


def _missing_fields(
    ruleset: RuleSet, athlete: AthleteProfile, modality: str | None
) -> tuple[str, ...]:
    """Fields that some category uses but the caller did not provide."""
    missing: list[str] = []
    categories = ruleset.categories
    if any(c.sex for c in categories) and athlete.sex is None:
        missing.append("sex")
    if any(c.age_min is not None or c.age_max is not None for c in categories) and (
        athlete.birth_date is None
    ):
        missing.append("birth_date")
    if any(c.belts for c in categories) and athlete.belt is None:
        missing.append("belt")
    if any(c.modality for c in categories) and modality is None:
        missing.append("modality")
    return tuple(missing)


def _matches(
    category: Category, athlete: AthleteProfile, age: int | None, modality: str | None
) -> bool:
    if category.sex and category.sex != athlete.sex:
        return False
    if category.modality and category.modality != modality:
        return False
    if category.belts and (athlete.belt or "").lower() not in category.belts:
        return False
    if age is not None:
        if category.age_min is not None and age < category.age_min:
            return False
        if category.age_max is not None and age > category.age_max:
            return False
    return True


def eligible_categories(
    ruleset: RuleSet,
    athlete: AthleteProfile,
    reference_date: date,
    modality: str | None = None,
    *,
    allow_unapproved: bool = False,
) -> list[Category]:
    """Return every category of ``ruleset`` the athlete is eligible for (possibly none).

    Args:
        ruleset: The rules to apply.
        athlete: Sex, birth date and belt of the athlete.
        reference_date: Date used to compute age (normally the competition date).
        modality: ``"gi"`` or ``"no_gi"`` for the event, if the ruleset distinguishes it.
        allow_unapproved: Permit non-approved rulesets (previews only).

    Raises:
        RuleSetNotApprovedError: Ruleset is not approved.
        MissingAthleteDataError: Required athlete data is absent.
    """
    if ruleset.status is not RuleSetStatus.APPROVED and not allow_unapproved:
        raise RuleSetNotApprovedError(
            f"Ruleset {ruleset.ruleset_id} {ruleset.version} is not approved"
        )
    missing = _missing_fields(ruleset, athlete, modality)
    if missing:
        raise MissingAthleteDataError(missing)

    age = (
        calculate_age(athlete.birth_date, reference_date, ruleset.age_basis)
        if athlete.birth_date is not None
        else None
    )
    return [c for c in ruleset.categories if _matches(c, athlete, age, modality)]


def find_category(
    ruleset: RuleSet,
    athlete: AthleteProfile,
    reference_date: date,
    modality: str | None = None,
    category_name: str | None = None,
    *,
    allow_unapproved: bool = False,
) -> Category:
    """Choose the category the athlete competes in.

    Args:
        ruleset: The rules to apply.
        athlete: Sex, birth date and belt of the athlete.
        reference_date: Date used to compute age.
        modality: ``"gi"`` or ``"no_gi"`` for the event, if the ruleset distinguishes it.
        category_name: The category declared at registration. Optional only when exactly one
            category fits (``AUTOMATIC`` rulesets); required when several fit.
        allow_unapproved: Permit non-approved rulesets (previews only).

    Raises:
        RuleSetNotApprovedError: Ruleset is not approved.
        MissingAthleteDataError: Required athlete data is absent.
        UnknownCategoryError: ``category_name`` is not in the ruleset.
        NotEligibleForCategoryError: The athlete does not qualify for ``category_name``.
        NoMatchingCategoryError: Nothing fits and no category was declared.
        AmbiguousCategoryError: Several fit and no category was declared.
    """
    eligible = eligible_categories(
        ruleset, athlete, reference_date, modality, allow_unapproved=allow_unapproved
    )
    if category_name is not None:
        for category in eligible:
            if category.name == category_name:
                return category
        if any(c.name == category_name for c in ruleset.categories):
            raise NotEligibleForCategoryError(f"Athlete is not eligible for '{category_name}'")
        raise UnknownCategoryError(f"Category '{category_name}' does not exist in the ruleset")
    if not eligible:
        raise NoMatchingCategoryError("No category fits this athlete in the selected ruleset")
    if len(eligible) > 1:
        names = ", ".join(c.name for c in eligible)
        raise AmbiguousCategoryError(f"Several categories fit ({names}); declare one")
    return eligible[0]


def find_band(category: Category, weight: Decimal) -> WeightBand:
    """Return the weight class of ``category`` containing ``weight``.

    Raises:
        WeightOutOfRangeError: ``weight`` is at/below the minimum or above the last class.
    """
    for band in category.bands():
        if band.contains(weight):
            return band
    raise WeightOutOfRangeError(f"Weight {weight} is outside the classes of '{category.name}'")


def classify(
    ruleset: RuleSet,
    athlete: AthleteProfile,
    weight: Decimal,
    unit: str,
    reference_date: date,
    modality: str | None = None,
    category_name: str | None = None,
    *,
    allow_unapproved: bool = False,
) -> Classification:
    """Classify a confirmed weight into category and weight class.

    Raises:
        UnitMismatchError: ``unit`` is not the ruleset unit.
        RulesEngineError: Any error documented in :func:`find_category` and :func:`find_band`.
    """
    if unit != ruleset.weight_unit:
        raise UnitMismatchError(f"Weight in '{unit}' but ruleset uses '{ruleset.weight_unit}'")
    category = find_category(
        ruleset,
        athlete,
        reference_date,
        modality,
        category_name,
        allow_unapproved=allow_unapproved,
    )
    band = find_band(category, weight)
    upper = band.upper_inclusive
    return Classification(
        ruleset_id=ruleset.ruleset_id,
        ruleset_version=ruleset.version,
        category_name=category.name,
        class_name=band.name,
        weight=weight,
        unit=unit,
        lower_exclusive=band.lower_exclusive,
        upper_inclusive=upper,
        margin_to_upper=None if upper is None else upper - weight,
        margin_to_lower=weight - band.lower_exclusive,
    )
