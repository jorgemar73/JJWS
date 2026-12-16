"""Compare a confirmed weight with the weight class the athlete registered in (Module 05).

The athlete chooses a category and weight class at registration. At the scale the question is
not "which class does this weight belong to?" but "does the athlete still fit the class they
entered?". Federation practice, encoded here:

* At or below the declared class limit: the athlete stays in the registered class. A **lighter**
  athlete is never moved down: the competitor decides which class to enter and may not be
  lowered to a smaller one (if nobody is in the bracket, the athlete simply does not compete;
  that is bracket logic, outside this project).
* Over the limit by **less than one kilogram** ("a few grams"): the referees decide together with
  the coaches, looking at the brackets so that everybody can fight. The software never decides:
  it reports ``OVER_NEEDS_REVIEW`` and the human decision is recorded with a reason. The athlete
  may also try again until the weigh-in window closes.
* Over the limit by **a kilogram or more**: the athlete moves to the next class automatically
  (``OVER_MOVE_UP``).

The kilogram boundary comes from the owner's description ("if it is already kilograms, it moves
up automatically"). It is an event setting (``move_up_threshold``), not a constant.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from jjws.rules.models import Category
from jjws.rules.rules_engine import RulesEngineError

DEFAULT_MOVE_UP_THRESHOLD = Decimal("1.00")
"""Excess (in the ruleset unit) from which the move up is automatic: one kilogram."""


class UnknownWeightClassError(RulesEngineError):
    """The declared weight class name does not exist in the category."""


class DeclaredClassVerdict(Enum):
    """Outcome of comparing a weight with the declared weight class."""

    WITHIN_DECLARED = "within_declared"
    OVER_NEEDS_REVIEW = "over_needs_review"
    OVER_MOVE_UP = "over_move_up"


@dataclass(frozen=True, slots=True)
class DeclaredClassCheck:
    """Result of :func:`check_declared_class`.

    Attributes:
        verdict: What happens next.
        category_name: Category checked.
        declared_class: Weight class the athlete registered in.
        actual_class: Class that contains the weight, or ``None`` if it is outside every class.
            Informational: a lighter athlete still competes in ``declared_class``. If the verdict is
            ``OVER_MOVE_UP`` and this is ``None`` there is no class above, so the case must go to
            the referees.
        weight: The confirmed weight.
        unit: Its unit.
        excess: ``weight`` minus the declared upper limit when above it, otherwise ``None``.
        move_up_threshold: Event setting used for the decision.
    """

    verdict: DeclaredClassVerdict
    category_name: str
    declared_class: str
    actual_class: str | None
    weight: Decimal
    unit: str
    excess: Decimal | None
    move_up_threshold: Decimal


def check_declared_class(
    category: Category,
    declared_class: str,
    weight: Decimal,
    unit: str,
    move_up_threshold: Decimal = DEFAULT_MOVE_UP_THRESHOLD,
) -> DeclaredClassCheck:
    """Decide how a weight relates to the athlete's declared weight class.

    Args:
        category: The category the athlete registered in.
        declared_class: Name of the registered weight class.
        weight: Confirmed weight, in the ruleset unit.
        unit: Unit of ``weight`` (reported back, never converted).
        move_up_threshold: Smallest excess that moves the athlete up automatically; a smaller
            excess is left to the referees. Must be greater than zero.

    Raises:
        ValueError: If ``move_up_threshold`` is not positive.
        UnknownWeightClassError: If ``declared_class`` is not in ``category``.
    """
    if move_up_threshold <= 0:
        raise ValueError("move_up_threshold must be greater than zero")
    bands = category.bands()
    declared = next((band for band in bands if band.name == declared_class), None)
    if declared is None:
        raise UnknownWeightClassError(f"'{declared_class}' is not a class of '{category.name}'")
    actual = next((band.name for band in bands if band.contains(weight)), None)

    excess: Decimal | None = None
    verdict = DeclaredClassVerdict.WITHIN_DECLARED
    if declared.upper_inclusive is not None and weight > declared.upper_inclusive:
        excess = weight - declared.upper_inclusive
        verdict = (
            DeclaredClassVerdict.OVER_MOVE_UP
            if excess >= move_up_threshold
            else DeclaredClassVerdict.OVER_NEEDS_REVIEW
        )

    return DeclaredClassCheck(
        verdict=verdict,
        category_name=category.name,
        declared_class=declared_class,
        actual_class=actual,
        weight=weight,
        unit=unit,
        excess=excess,
        move_up_threshold=move_up_threshold,
    )
