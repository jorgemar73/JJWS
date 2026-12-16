"""Domain models of a versioned competition ruleset (Module 05).

A *ruleset* belongs to one organiser (AJP, IBJJF, a federation...) and is immutable once
approved: any change is a new ``version``. Every weigh-in stores the ruleset id and version
it was evaluated with, so later rule changes never rewrite past results.

Weight classes follow the convention confirmed by the federation: a class covers the
interval ``(lower, upper]`` -- **open below, closed above**. A class "48.01 to 52.00 kg"
therefore contains 52.00 and excludes 48.00. Classes of a category are defined by ascending
upper limits only, so gaps and overlaps between them are impossible by construction.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Final

SEX_VALUES: Final = ("male", "female")
MODALITY_VALUES: Final = ("gi", "no_gi")
SUPPORTED_RULESET_UNITS: Final = ("kg", "lb")


class RuleSetStatus(Enum):
    """Lifecycle of a ruleset. Only ``APPROVED`` rulesets can classify athletes."""

    DRAFT = "draft"
    APPROVED = "approved"
    ARCHIVED = "archived"


class AgeBasis(Enum):
    """How an athlete's age is derived; it differs between organisers (open question)."""

    BIRTH_YEAR = "birth_year"  # competition year minus birth year
    EXACT = "exact"  # completed years on the reference date


class CategorySelection(Enum):
    """Who chooses the category when an athlete is eligible for several.

    ``AUTOMATIC``: categories must not overlap; the engine picks the single match.
    ``DECLARED``: overlaps are legitimate (e.g. a Master may also enter Adult) and the athlete
    declares the category at registration; the engine only checks eligibility for it.
    """

    AUTOMATIC = "automatic"
    DECLARED = "declared"


@dataclass(frozen=True, slots=True)
class WeightClassLimit:
    """One weight class as entered: a name and its inclusive upper limit.

    Attributes:
        name: Display name, e.g. ``"Light"``.
        upper_limit: Inclusive upper bound in the ruleset unit, or ``None`` for the open-ended
            heaviest class (only allowed as the last class).
    """

    name: str
    upper_limit: Decimal | None


@dataclass(frozen=True, slots=True)
class WeightBand:
    """A weight class with its computed bounds: ``lower_exclusive < weight <= upper_inclusive``."""

    name: str
    lower_exclusive: Decimal
    upper_inclusive: Decimal | None

    def contains(self, weight: Decimal) -> bool:
        """Whether ``weight`` falls in this band (exact comparison, no rounding)."""
        if weight <= self.lower_exclusive:
            return False
        return self.upper_inclusive is None or weight <= self.upper_inclusive


@dataclass(frozen=True, slots=True)
class Category:
    """A division of athletes (sex, age range, belts, modality) with its weight classes.

    ``None`` / empty criteria mean "any". Categories of one ruleset must not overlap for the
    same athlete (checked by the validator).

    Attributes:
        name: Unique name inside the ruleset.
        classes: Weight classes in ascending order of ``upper_limit``.
        sex: ``"male"``, ``"female"`` or ``None`` (any).
        age_min: Lowest age (inclusive) or ``None``.
        age_max: Highest age (inclusive) or ``None``.
        belts: Lower-case belt names; empty means any belt.
        modality: ``"gi"``, ``"no_gi"`` or ``None`` (any).
        minimum_weight: Exclusive lower bound of the first class (normally 0).
    """

    name: str
    classes: tuple[WeightClassLimit, ...]
    sex: str | None = None
    age_min: int | None = None
    age_max: int | None = None
    belts: frozenset[str] = frozenset()
    modality: str | None = None
    minimum_weight: Decimal = Decimal(0)

    def bands(self) -> tuple[WeightBand, ...]:
        """Return the weight classes with their lower bounds derived from the previous class."""
        bands: list[WeightBand] = []
        lower = self.minimum_weight
        for limit in self.classes:
            bands.append(WeightBand(limit.name, lower, limit.upper_limit))
            if limit.upper_limit is not None:
                lower = limit.upper_limit
        return tuple(bands)


@dataclass(frozen=True, slots=True)
class RuleSet:
    """A complete, versioned set of categories from one organiser.

    Attributes:
        ruleset_id: Stable identifier, e.g. ``"ajp-2026"``.
        version: Version label; any rule change requires a new one.
        organizer: Organisation that publishes the rules.
        source: Where the rules were taken from (document, URL, date). Mandatory for audit.
        weight_unit: ``"kg"`` or ``"lb"``; readings must arrive in this unit.
        age_basis: How age is calculated (see :class:`AgeBasis`). No default on purpose.
        categories: The categories.
        category_selection: Whether the engine picks the category or the athlete declares it.
        limit_decimals: Maximum decimals allowed in limits (2 = hundredths of a kilogram).
        effective_date: First date the rules apply, if known.
        status: Lifecycle state.
        approved_by: Person who approved it (set together with ``approved_at``).
        approved_at: UTC approval time.
    """

    ruleset_id: str
    version: str
    organizer: str
    source: str
    weight_unit: str
    age_basis: AgeBasis
    categories: tuple[Category, ...]
    category_selection: CategorySelection = CategorySelection.AUTOMATIC
    limit_decimals: int = 2
    effective_date: date | None = None
    status: RuleSetStatus = RuleSetStatus.DRAFT
    approved_by: str | None = None
    approved_at: datetime | None = None
