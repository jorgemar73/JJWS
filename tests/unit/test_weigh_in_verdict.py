from decimal import Decimal

import pytest

from jjws.i18n import VERDICT_MESSAGES, describe_verdict
from jjws.rules.weigh_in_verdict import (
    DeclaredClassVerdict as Verdict,
)
from jjws.rules.weigh_in_verdict import (
    UnknownWeightClassError,
    check_declared_class,
)

THRESHOLD = Decimal("1.00")


@pytest.fixture
def category(ruleset_factory):
    return ruleset_factory().categories[0]  # limits 48 / 52 / 57 / 60 / open


def check(category, declared, weight, threshold=THRESHOLD):
    return check_declared_class(category, declared, Decimal(weight), "kg", threshold)


# ---------------------------------------------------- the federation's practice
@pytest.mark.parametrize("weight", ["48.01", "50.00", "52.00"])
def test_up_to_the_declared_limit_is_fine(category, weight):
    result = check(category, "Up to 52", weight)
    assert result.verdict is Verdict.WITHIN_DECLARED
    assert result.excess is None
    assert result.actual_class == "Up to 52"


def test_a_few_grams_over_goes_to_the_referees_not_to_the_software(category):
    result = check(category, "Up to 52", "52.03")
    assert result.verdict is Verdict.OVER_NEEDS_REVIEW
    assert result.excess == Decimal("0.03")
    assert result.actual_class == "Up to 57"  # where the weight would land if they moved up


def test_under_a_kilogram_over_is_still_a_referee_decision(category):
    assert check(category, "Up to 52", "52.99").verdict is Verdict.OVER_NEEDS_REVIEW


def test_a_full_kilogram_over_moves_the_athlete_up_automatically(category):
    result = check(category, "Up to 52", "53.00")
    assert result.verdict is Verdict.OVER_MOVE_UP
    assert (result.excess, result.actual_class) == (Decimal("1.00"), "Up to 57")
    assert check(category, "Up to 52", "54.20").verdict is Verdict.OVER_MOVE_UP


def test_the_threshold_is_an_event_setting(category):
    assert check(category, "Up to 52", "52.30", Decimal("0.25")).verdict is Verdict.OVER_MOVE_UP
    assert (
        check(category, "Up to 52", "52.30", Decimal("2.00")).verdict is Verdict.OVER_NEEDS_REVIEW
    )


# ------------------------------------------------------------------ edge cases
def test_a_lighter_athlete_stays_in_the_registered_class_and_is_never_moved_down(category):
    result = check(category, "Up to 57", "50.00")
    assert result.verdict is Verdict.WITHIN_DECLARED
    assert result.excess is None
    assert result.actual_class == "Up to 52"  # informational only


def test_the_open_ended_class_has_no_upper_limit_to_exceed(category):
    assert check(category, "Over 60", "250.00").verdict is Verdict.WITHIN_DECLARED


def test_over_a_closed_last_class_has_no_class_to_move_to(ruleset_factory):
    base = ruleset_factory().categories[0]
    closed = type(base)(base.name, base.classes[:-1], base.sex, base.age_min, base.age_max)
    assert check(closed, "Up to 60", "60.50").verdict is Verdict.OVER_NEEDS_REVIEW
    result = check(closed, "Up to 60", "61.50")
    assert result.verdict is Verdict.OVER_MOVE_UP
    assert result.actual_class is None  # no class above: the interface must send it to the referees


def test_a_weight_at_or_below_the_minimum_belongs_to_no_class(category):
    result = check(category, "Up to 48", "0")
    assert result.verdict is Verdict.WITHIN_DECLARED
    assert result.actual_class is None


def test_unknown_declared_class_and_negative_margin_are_refused(category):
    with pytest.raises(UnknownWeightClassError):
        check(category, "Up to 99", "50")
    for bad in ("0", "-0.1"):
        with pytest.raises(ValueError, match="greater than zero"):
            check(category, "Up to 52", "50", Decimal(bad))


def test_the_result_carries_everything_for_the_audit_record(category):
    result = check(category, "Up to 52", "52.03")
    assert (result.category_name, result.declared_class) == ("Adult F", "Up to 52")
    assert (result.weight, result.unit, result.move_up_threshold) == (
        Decimal("52.03"),
        "kg",
        THRESHOLD,
    )


# ----------------------------------------------------------------- messages
def test_every_verdict_has_a_message_in_every_language():
    for language in ("es", "en"):
        assert set(VERDICT_MESSAGES[language]) == set(Verdict)


def test_messages_show_the_excess_and_the_new_class(category):
    review = describe_verdict(check(category, "Up to 52", "52.03"))
    move = describe_verdict(check(category, "Up to 52", "54.20"), "en")
    assert "0.03 kg" in review
    assert "árbitros" in review
    assert "2.20 kg" in move
    assert "Up to 57" in move


def test_unsupported_language_is_refused(category):
    with pytest.raises(ValueError, match="Unsupported language"):
        describe_verdict(check(category, "Up to 52", "50"), "fr")
