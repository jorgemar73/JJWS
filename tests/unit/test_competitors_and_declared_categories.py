from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from jjws.competitors.models import Competitor, Registration, missing_guardian_authorization
from jjws.rules import rules_engine as engine
from jjws.rules.models import CategorySelection
from jjws.rules.ruleset_io import content_hash, ruleset_from_dict, ruleset_to_dict
from jjws.rules.validators import RuleIssueCode, validate_ruleset

TODAY = date(2026, 12, 4)


def athlete(**kw):
    values = {
        "id": "c1",
        "registration_code": "R-1",
        "first_name": "Ana",
        "last_name": "Pérez",
        "sex": "female",
        "birth_date": date(2000, 6, 15),
        "belt": "blue",
    }
    values.update(kw)
    return Competitor(**values)


def registration(**kw):
    values = {
        "id": "r1",
        "competitor_id": "c1",
        "tournament_id": "t1",
        "category_name": "Adult F",
        "weight_class_name": "Up to 52",
    }
    values.update(kw)
    return Registration(**values)


# ------------------------------------------------------------- competitor model
def test_competitor_feeds_the_rules_engine_and_hides_personal_data():
    person = athlete()
    assert person.full_name == "Ana Pérez"
    assert person.to_profile() == engine.AthleteProfile("female", date(2000, 6, 15), "blue")
    assert "2000" not in repr(person)


@pytest.mark.parametrize(
    ("birth", "expected"),
    [
        (date(2008, 12, 5), True),  # turns 18 tomorrow
        (date(2008, 12, 4), False),  # turns 18 today
        (date(2000, 1, 1), False),
        (None, None),
    ],
)
def test_minor_status_uses_completed_years(birth, expected):
    assert athlete(birth_date=birth).is_minor(TODAY) is expected


def test_age_of_majority_is_legal_not_the_federations_birth_year_basis():
    born_late_2008 = athlete(birth_date=date(2008, 12, 31))
    assert born_late_2008.is_minor(date(2026, 12, 4)) is True  # 17 completed, 18 by birth year


def test_registration_hides_the_guardian_name():
    assert "Maria" not in repr(registration(guardian_name="Maria Lopez"))


@pytest.mark.parametrize(
    ("birth", "authorised", "blocked"),
    [
        (date(2010, 1, 1), None, True),
        (date(2010, 1, 1), date(2026, 11, 1), False),
        (date(2000, 1, 1), None, False),
        (None, None, True),  # unknown age: cannot prove adulthood
        (None, date(2026, 11, 1), False),
    ],
)
def test_minors_need_the_guardian_authorisation(birth, authorised, blocked):
    person = athlete(birth_date=birth)
    reg = registration(guardian_authorization_on=authorised)
    assert missing_guardian_authorization(person, reg, TODAY) is blocked


# ------------------------------------------------- declared category selection
@pytest.fixture
def adult_and_master(ruleset_factory):
    """Adult (18+) and Master (30+) overlap by design: a Master may also enter Adult."""
    base = ruleset_factory()
    adult = replace(
        base.categories[0],
        name="Adult",
        age_min=18,
        age_max=None,
        sex=None,
        belts=frozenset(),
        modality=None,
    )
    master = replace(adult, name="Master 1", age_min=30)
    return replace(base, categories=(adult, master), category_selection=CategorySelection.DECLARED)


MASTER = engine.AthleteProfile("female", date(1990, 1, 1), "blue")  # 36 on the birth-year basis


def test_overlapping_categories_are_legitimate_when_the_athlete_declares_one(adult_and_master):
    assert validate_ruleset(adult_and_master) == []
    automatic = replace(adult_and_master, category_selection=CategorySelection.AUTOMATIC)
    assert RuleIssueCode.OVERLAPPING_CATEGORIES in [i.code for i in validate_ruleset(automatic)]


def test_a_master_is_eligible_for_both_and_must_say_which(adult_and_master):
    names = [c.name for c in engine.eligible_categories(adult_and_master, MASTER, TODAY)]
    assert names == ["Adult", "Master 1"]
    with pytest.raises(engine.AmbiguousCategoryError, match="declare one"):
        engine.find_category(adult_and_master, MASTER, TODAY)


@pytest.mark.parametrize("declared", ["Adult", "Master 1"])
def test_the_declared_category_decides(adult_and_master, declared):
    result = engine.classify(
        adult_and_master, MASTER, Decimal("50"), "kg", TODAY, category_name=declared
    )
    assert result.category_name == declared


def test_a_younger_athlete_cannot_declare_master(adult_and_master):
    young = engine.AthleteProfile("female", date(2004, 1, 1), "blue")
    with pytest.raises(engine.NotEligibleForCategoryError):
        engine.find_category(adult_and_master, young, TODAY, category_name="Master 1")
    assert engine.find_category(adult_and_master, young, TODAY).name == "Adult"


def test_an_unknown_declared_category_is_reported_separately(adult_and_master):
    with pytest.raises(engine.UnknownCategoryError):
        engine.find_category(adult_and_master, MASTER, TODAY, category_name="Teen")


def test_category_selection_survives_serialisation_and_changes_the_hash(adult_and_master):
    restored = ruleset_from_dict(ruleset_to_dict(adult_and_master))
    assert restored.category_selection is CategorySelection.DECLARED
    automatic = replace(adult_and_master, category_selection=CategorySelection.AUTOMATIC)
    assert content_hash(automatic) != content_hash(adult_and_master)


def test_files_written_before_this_field_default_to_automatic(adult_and_master):
    data = ruleset_to_dict(adult_and_master)
    del data["category_selection"]
    assert ruleset_from_dict(data).category_selection is CategorySelection.AUTOMATIC
