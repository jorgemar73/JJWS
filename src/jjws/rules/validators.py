"""Ruleset validation (Module 05).

A ruleset must be proven coherent *before* it can be approved: an error here would later put
an athlete in the wrong category. :func:`validate_ruleset` returns **every** problem found as
:class:`RuleIssue` objects (stable code + location), which the operator interface translates
with :func:`jjws.i18n.describe_issue`. An empty list means the ruleset is valid.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from itertools import combinations

from jjws.rules.models import (
    MODALITY_VALUES,
    SEX_VALUES,
    SUPPORTED_RULESET_UNITS,
    Category,
    CategorySelection,
    RuleSet,
)

MAX_LIMIT_DECIMALS = 4


class RuleIssueCode(Enum):
    """Stable identifiers of validation problems (translated by ``jjws.i18n``)."""

    MISSING_METADATA = "missing_metadata"
    UNSUPPORTED_UNIT = "unsupported_unit"
    INVALID_DECIMALS_SETTING = "invalid_decimals_setting"
    NO_CATEGORIES = "no_categories"
    DUPLICATE_CATEGORY_NAME = "duplicate_category_name"
    NO_WEIGHT_CLASSES = "no_weight_classes"
    DUPLICATE_CLASS_NAME = "duplicate_class_name"
    INVALID_LIMIT = "invalid_limit"
    LIMIT_TOO_MANY_DECIMALS = "limit_too_many_decimals"
    LIMITS_NOT_ASCENDING = "limits_not_ascending"
    OPEN_CLASS_NOT_LAST = "open_class_not_last"
    INVALID_MINIMUM_WEIGHT = "invalid_minimum_weight"
    INVALID_AGE_RANGE = "invalid_age_range"
    INVALID_SEX = "invalid_sex"
    INVALID_MODALITY = "invalid_modality"
    OVERLAPPING_CATEGORIES = "overlapping_categories"


@dataclass(frozen=True, slots=True)
class RuleIssue:
    """One validation problem.

    Attributes:
        code: What is wrong.
        location: Where, e.g. ``"category 'Adult F'"`` or ``"ruleset"``.
        detail: Extra value to show (a limit, a field name, another category).
    """

    code: RuleIssueCode
    location: str
    detail: str = ""


def _decimals(value: Decimal) -> int:
    """Number of digits after the decimal point (``Decimal("52.00")`` -> 2)."""
    exponent = value.as_tuple().exponent
    return max(0, -exponent) if isinstance(exponent, int) else 0


def _validate_metadata(ruleset: RuleSet) -> list[RuleIssue]:
    issues: list[RuleIssue] = []
    for field_name in ("ruleset_id", "version", "organizer", "source"):
        if not getattr(ruleset, field_name).strip():
            issues.append(RuleIssue(RuleIssueCode.MISSING_METADATA, "ruleset", field_name))
    if ruleset.weight_unit not in SUPPORTED_RULESET_UNITS:
        issues.append(RuleIssue(RuleIssueCode.UNSUPPORTED_UNIT, "ruleset", ruleset.weight_unit))
    if not 0 <= ruleset.limit_decimals <= MAX_LIMIT_DECIMALS:
        issues.append(
            RuleIssue(
                RuleIssueCode.INVALID_DECIMALS_SETTING, "ruleset", str(ruleset.limit_decimals)
            )
        )
    if not ruleset.categories:
        issues.append(RuleIssue(RuleIssueCode.NO_CATEGORIES, "ruleset"))
    return issues


def _validate_limits(category: Category, where: str, max_decimals: int) -> list[RuleIssue]:
    issues: list[RuleIssue] = []
    if not category.classes:
        return [RuleIssue(RuleIssueCode.NO_WEIGHT_CLASSES, where)]

    if not category.minimum_weight.is_finite() or category.minimum_weight < 0:
        issues.append(
            RuleIssue(RuleIssueCode.INVALID_MINIMUM_WEIGHT, where, str(category.minimum_weight))
        )

    names: set[str] = set()
    previous = category.minimum_weight
    last_index = len(category.classes) - 1
    for index, weight_class in enumerate(category.classes):
        if weight_class.name in names:
            issues.append(RuleIssue(RuleIssueCode.DUPLICATE_CLASS_NAME, where, weight_class.name))
        names.add(weight_class.name)

        limit = weight_class.upper_limit
        if limit is None:
            if index != last_index:
                issues.append(
                    RuleIssue(RuleIssueCode.OPEN_CLASS_NOT_LAST, where, weight_class.name)
                )
            continue
        if not limit.is_finite() or limit <= 0:
            issues.append(RuleIssue(RuleIssueCode.INVALID_LIMIT, where, str(limit)))
            continue
        if _decimals(limit) > max_decimals:
            issues.append(RuleIssue(RuleIssueCode.LIMIT_TOO_MANY_DECIMALS, where, str(limit)))
        if limit <= previous:
            issues.append(RuleIssue(RuleIssueCode.LIMITS_NOT_ASCENDING, where, str(limit)))
        previous = limit
    return issues


def _validate_criteria(category: Category, where: str) -> list[RuleIssue]:
    issues: list[RuleIssue] = []
    low, high = category.age_min, category.age_max
    if (low is not None and low < 0) or (low is not None and high is not None and low > high):
        issues.append(RuleIssue(RuleIssueCode.INVALID_AGE_RANGE, where, f"{low}-{high}"))
    if category.sex is not None and category.sex not in SEX_VALUES:
        issues.append(RuleIssue(RuleIssueCode.INVALID_SEX, where, category.sex))
    if category.modality is not None and category.modality not in MODALITY_VALUES:
        issues.append(RuleIssue(RuleIssueCode.INVALID_MODALITY, where, category.modality))
    return issues


def categories_overlap(first: Category, second: Category) -> bool:
    """Whether some athlete could belong to both categories (an ambiguity).

    Only an error when the ruleset selects categories automatically.
    """
    if first.sex and second.sex and first.sex != second.sex:
        return False
    if first.modality and second.modality and first.modality != second.modality:
        return False
    if first.belts and second.belts and not first.belts & second.belts:
        return False
    low = max(first.age_min or 0, second.age_min or 0)
    highs = [age for age in (first.age_max, second.age_max) if age is not None]
    return not highs or low <= min(highs)


def validate_ruleset(ruleset: RuleSet) -> list[RuleIssue]:
    """Return every problem found in ``ruleset`` (empty list = valid)."""
    issues = _validate_metadata(ruleset)

    seen: set[str] = set()
    for category in ruleset.categories:
        where = f"category '{category.name}'"
        if not category.name.strip() or category.name in seen:
            issues.append(RuleIssue(RuleIssueCode.DUPLICATE_CATEGORY_NAME, where, category.name))
        seen.add(category.name)
        issues += _validate_limits(category, where, ruleset.limit_decimals)
        issues += _validate_criteria(category, where)

    if ruleset.category_selection is CategorySelection.DECLARED:
        return issues  # overlaps are legitimate: the athlete declares the category
    for first, second in combinations(ruleset.categories, 2):
        if categories_overlap(first, second):
            issues.append(
                RuleIssue(
                    RuleIssueCode.OVERLAPPING_CATEGORIES,
                    f"category '{first.name}'",
                    second.name,
                )
            )
    return issues
