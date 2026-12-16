from dataclasses import replace
from decimal import Decimal

import pytest

from jjws.rules.models import Category, WeightClassLimit
from jjws.rules.validators import RuleIssueCode as Code
from jjws.rules.validators import categories_overlap, validate_ruleset


def codes(ruleset):
    return [issue.code for issue in validate_ruleset(ruleset)]


def with_classes(ruleset_factory, *limits, **category_changes):
    base = ruleset_factory()
    classes = tuple(
        WeightClassLimit(f"C{i}", None if v is None else Decimal(v)) for i, v in enumerate(limits)
    )
    return replace(
        base, categories=(replace(base.categories[0], classes=classes, **category_changes),)
    )


def test_the_fixture_ruleset_is_valid(ruleset_factory):
    assert validate_ruleset(ruleset_factory()) == []


@pytest.mark.parametrize("field", ["ruleset_id", "version", "organizer", "source"])
def test_mandatory_metadata_cannot_be_blank(ruleset_factory, field):
    issues = validate_ruleset(ruleset_factory(**{field: "  "}))
    assert [(i.code, i.detail) for i in issues] == [(Code.MISSING_METADATA, field)]


def test_unit_and_decimals_setting_are_checked(ruleset_factory):
    assert codes(ruleset_factory(weight_unit="stone")) == [Code.UNSUPPORTED_UNIT]
    assert codes(ruleset_factory(limit_decimals=9)) == [Code.INVALID_DECIMALS_SETTING]


def test_empty_ruleset_is_refused(ruleset_factory):
    assert codes(ruleset_factory(categories=())) == [Code.NO_CATEGORIES]


@pytest.mark.parametrize(
    ("limits", "expected"),
    [
        (("48", "52", "52", None), Code.LIMITS_NOT_ASCENDING),
        (("52", "48"), Code.LIMITS_NOT_ASCENDING),
        (("48.001",), Code.LIMIT_TOO_MANY_DECIMALS),
        (("0", "5"), Code.INVALID_LIMIT),
        ((None, "52"), Code.OPEN_CLASS_NOT_LAST),
        ((), Code.NO_WEIGHT_CLASSES),
    ],
)
def test_weight_limit_problems_are_detected(ruleset_factory, limits, expected):
    assert expected in codes(with_classes(ruleset_factory, *limits))


def test_non_finite_limits_are_invalid(ruleset_factory):
    assert Code.INVALID_LIMIT in codes(with_classes(ruleset_factory, "NaN"))


def test_first_limit_must_exceed_the_minimum_weight(ruleset_factory):
    ruleset = with_classes(ruleset_factory, "10", minimum_weight=Decimal(10))
    assert Code.LIMITS_NOT_ASCENDING in codes(ruleset)


def test_duplicate_class_and_category_names(ruleset_factory):
    base = ruleset_factory()
    dup_classes = (WeightClassLimit("A", Decimal(50)), WeightClassLimit("A", None))
    ruleset = replace(base, categories=(replace(base.categories[0], classes=dup_classes),))
    assert codes(ruleset) == [Code.DUPLICATE_CLASS_NAME]
    twin = replace(base.categories[0], sex="male")
    assert Code.DUPLICATE_CATEGORY_NAME in codes(
        replace(base, categories=(base.categories[0], twin))
    )


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"age_min": 30, "age_max": 18}, Code.INVALID_AGE_RANGE),
        ({"age_min": -1}, Code.INVALID_AGE_RANGE),
        ({"sex": "other"}, Code.INVALID_SEX),
        ({"modality": "mma"}, Code.INVALID_MODALITY),
        ({"minimum_weight": Decimal(-1)}, Code.INVALID_MINIMUM_WEIGHT),
    ],
)
def test_category_criteria_are_checked(ruleset_factory, change, expected):
    base = ruleset_factory()
    assert expected in codes(replace(base, categories=(replace(base.categories[0], **change),)))


def test_every_problem_is_reported_at_once_not_just_the_first(ruleset_factory):
    ruleset = with_classes(ruleset_factory, "52", "48.001", sex="x")
    assert {Code.LIMITS_NOT_ASCENDING, Code.LIMIT_TOO_MANY_DECIMALS, Code.INVALID_SEX} <= set(
        codes(ruleset)
    )


# ------------------------------------------------------------------- overlaps
def cat(name="A", **kw):
    return Category(name, (WeightClassLimit("x", None),), **kw)


@pytest.mark.parametrize(
    ("first", "second", "overlap"),
    [
        (cat(sex="male"), cat(sex="female"), False),
        (cat(sex="male"), cat(), True),
        (cat(age_min=18, age_max=29), cat(age_min=30), False),
        (cat(age_min=18, age_max=29), cat(age_min=29), True),
        (cat(age_max=17), cat(age_min=18), False),
        (cat(belts=frozenset({"white"})), cat(belts=frozenset({"blue"})), False),
        (cat(belts=frozenset({"white", "blue"})), cat(belts=frozenset({"blue"})), True),
        (cat(belts=frozenset({"white"})), cat(), True),
        (cat(modality="gi"), cat(modality="no_gi"), False),
        (cat(modality="gi"), cat(), True),
        (cat(), cat(), True),
    ],
)
def test_overlap_detection(first, second, overlap):
    assert categories_overlap(first, second) is overlap
    assert categories_overlap(second, first) is overlap


def test_overlapping_categories_make_the_ruleset_invalid(ruleset_factory):
    base = ruleset_factory()
    twin = replace(base.categories[0], name="Twin")
    issues = validate_ruleset(replace(base, categories=(base.categories[0], twin)))
    assert [(i.code, i.detail) for i in issues] == [(Code.OVERLAPPING_CATEGORIES, "Twin")]
