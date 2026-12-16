import random
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from jjws.rules import rules_engine as engine
from jjws.rules.models import AgeBasis, Category, RuleSetStatus, WeightClassLimit

ATHLETE = engine.AthleteProfile(sex="female", birth_date=date(2000, 6, 15), belt="Blue")
TODAY = date(2026, 12, 4)


def classify(ruleset, weight, **kwargs):
    return engine.classify(
        ruleset,
        kwargs.pop("athlete", ATHLETE),
        Decimal(weight),
        kwargs.pop("unit", "kg"),
        TODAY,
        kwargs.pop("modality", "no_gi"),
        **kwargs,
    )


# ------------------------------------------- the federation's boundary convention
@pytest.mark.parametrize(
    ("weight", "expected"),
    [
        ("0.01", "Up to 48"),
        ("48.00", "Up to 48"),
        ("48.01", "Up to 52"),
        ("52.00", "Up to 52"),
        ("52.01", "Up to 57"),
        ("57.00", "Up to 57"),
        ("57.01", "Up to 60"),
        ("60.00", "Up to 60"),
        ("60.01", "Over 60"),
        ("350.00", "Over 60"),
    ],
)
def test_upper_limit_is_inclusive_and_lower_limit_exclusive(ruleset_factory, weight, expected):
    assert classify(ruleset_factory(), weight).class_name == expected


def test_comparison_is_exact_so_a_hair_above_the_limit_moves_up(ruleset_factory):
    assert classify(ruleset_factory(), "52.004").class_name == "Up to 57"


def test_margins_tell_the_interface_how_close_to_a_limit_the_weight_is(ruleset_factory):
    result = classify(ruleset_factory(), "51.95")
    assert (result.lower_exclusive, result.upper_inclusive) == (Decimal("48.00"), Decimal("52.00"))
    assert result.margin_to_upper == Decimal("0.05")
    assert result.margin_to_lower == Decimal("3.95")


def test_open_ended_class_has_no_upper_margin(ruleset_factory):
    result = classify(ruleset_factory(), "75.50")
    assert result.upper_inclusive is None
    assert result.margin_to_upper is None


def test_result_records_the_ruleset_identity_for_the_audit_trail(ruleset_factory):
    result = classify(ruleset_factory(), "50.00")
    assert (result.ruleset_id, result.ruleset_version, result.unit) == ("test-2026", "1.0", "kg")
    assert (result.category_name, result.weight) == ("Adult F", Decimal("50.00"))


@pytest.mark.parametrize("weight", ["0", "0.00", "-1"])
def test_zero_or_negative_weight_is_out_of_range(ruleset_factory, weight):
    with pytest.raises(engine.WeightOutOfRangeError):
        classify(ruleset_factory(), weight)


def test_a_closed_last_class_rejects_heavier_weights(ruleset_factory):
    base = ruleset_factory()
    closed = replace(base.categories[0], classes=base.categories[0].classes[:-1])
    ruleset = replace(base, categories=(closed,))
    assert classify(ruleset, "60.00").class_name == "Up to 60"
    with pytest.raises(engine.WeightOutOfRangeError):
        classify(ruleset, "60.01")


def test_minimum_weight_is_an_exclusive_floor(ruleset_factory):
    base = ruleset_factory()
    ruleset = replace(base, categories=(replace(base.categories[0], minimum_weight=Decimal(30)),))
    assert classify(ruleset, "30.01").class_name == "Up to 48"
    with pytest.raises(engine.WeightOutOfRangeError):
        classify(ruleset, "30.00")


@pytest.mark.parametrize("seed", range(10))
def test_every_hundredth_maps_to_exactly_one_class_and_order_is_monotonic(seed):
    rng = random.Random(seed)
    limits = sorted({Decimal(rng.randint(100, 20000)) / 100 for _ in range(rng.randint(1, 8))})
    classes = tuple(WeightClassLimit(f"C{i}", limit) for i, limit in enumerate(limits))
    category = Category("Any", (*classes, WeightClassLimit("Open", None)))
    previous_index = 0
    for hundredths in range(1, int(limits[-1] * 100) + 200):
        weight = Decimal(hundredths) / 100
        containing = [i for i, band in enumerate(category.bands()) if band.contains(weight)]
        assert len(containing) == 1
        assert containing[0] >= previous_index
        previous_index = containing[0]


# ---------------------------------------------------------------- guard rails
def test_unapproved_ruleset_cannot_classify(ruleset_factory):
    draft = ruleset_factory(status=RuleSetStatus.DRAFT)
    with pytest.raises(engine.RuleSetNotApprovedError):
        classify(draft, "50")
    assert classify(draft, "50", allow_unapproved=True).class_name == "Up to 52"


def test_weight_in_the_wrong_unit_is_refused_not_converted(ruleset_factory):
    with pytest.raises(engine.UnitMismatchError):
        classify(ruleset_factory(), "110", unit="lb")


@pytest.mark.parametrize(
    ("athlete", "modality", "missing"),
    [
        (engine.AthleteProfile(None, date(2000, 1, 1), "blue"), "no_gi", ("sex",)),
        (engine.AthleteProfile("female", None, "blue"), "no_gi", ("birth_date",)),
        (engine.AthleteProfile("female", date(2000, 1, 1), None), "no_gi", ("belt",)),
        (ATHLETE, None, ("modality",)),
        (engine.AthleteProfile(), None, ("sex", "birth_date", "belt", "modality")),
    ],
)
def test_missing_data_is_reported_instead_of_guessed(ruleset_factory, athlete, modality, missing):
    with pytest.raises(engine.MissingAthleteDataError) as error:
        classify(ruleset_factory(), "50", athlete=athlete, modality=modality)
    assert error.value.missing == missing


@pytest.mark.parametrize(
    "athlete",
    [
        engine.AthleteProfile("male", date(2000, 6, 15), "blue"),  # sex
        engine.AthleteProfile("female", date(2012, 6, 15), "blue"),  # too young
        engine.AthleteProfile("female", date(1980, 6, 15), "blue"),  # too old
        engine.AthleteProfile("female", date(2000, 6, 15), "black"),
    ],  # belt not listed
)
def test_athlete_outside_every_category_is_reported(ruleset_factory, athlete):
    with pytest.raises(engine.NoMatchingCategoryError):
        classify(ruleset_factory(), "50", athlete=athlete)


def test_belt_comparison_ignores_case(ruleset_factory):
    athlete = engine.AthleteProfile("female", date(2000, 6, 15), "BLUE")
    assert classify(ruleset_factory(), "50", athlete=athlete).class_name == "Up to 52"


def test_overlapping_categories_are_reported_not_resolved_silently(ruleset_factory):
    base = ruleset_factory()
    twin = replace(base.categories[0], name="Twin")
    with pytest.raises(engine.AmbiguousCategoryError, match="Adult F, Twin"):
        classify(replace(base, categories=(base.categories[0], twin)), "50")


def test_personal_data_is_kept_out_of_repr():
    assert "2000" not in repr(ATHLETE)


# ------------------------------------------------------------------------ age
@pytest.mark.parametrize(
    ("birth", "reference", "basis", "expected"),
    [
        (date(2000, 12, 31), date(2026, 1, 1), AgeBasis.BIRTH_YEAR, 26),
        (date(2000, 12, 31), date(2026, 1, 1), AgeBasis.EXACT, 25),
        (date(2000, 6, 15), date(2026, 6, 15), AgeBasis.EXACT, 26),  # birthday today
        (date(2000, 6, 15), date(2026, 6, 14), AgeBasis.EXACT, 25),  # day before
        (date(2000, 2, 29), date(2026, 2, 28), AgeBasis.EXACT, 25),
        (date(2000, 2, 29), date(2026, 3, 1), AgeBasis.EXACT, 26),
    ],
)
def test_age_depends_on_the_rulesets_basis(birth, reference, basis, expected):
    assert engine.calculate_age(birth, reference, basis) == expected


def test_age_basis_can_change_the_category(ruleset_factory):
    athlete = engine.AthleteProfile("female", date(1997, 12, 31), "blue")
    by_year = ruleset_factory(age_basis=AgeBasis.BIRTH_YEAR)  # 29 on 2026-12-04 -> fits 18-29
    assert classify(by_year, "50", athlete=athlete).category_name == "Adult F"
    older = engine.AthleteProfile("female", date(1996, 12, 31), "blue")
    with pytest.raises(engine.NoMatchingCategoryError):
        classify(by_year, "50", athlete=older)  # 30 by year difference
    exact = ruleset_factory(age_basis=AgeBasis.EXACT)
    assert classify(exact, "50", athlete=older).category_name == "Adult F"  # still 29
