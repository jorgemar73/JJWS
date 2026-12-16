from decimal import Decimal

import pytest

from jjws.weighing.unit_converter import UnsupportedUnitError, to_kg


def test_grams_to_kg():
    assert to_kg(Decimal(500), "g") == Decimal("0.500")


def test_kg_is_identity():
    assert to_kg(Decimal("75.25"), "kg") == Decimal("75.25")


def test_pound_uses_the_exact_international_definition():
    assert to_kg(Decimal(1), "lb") == Decimal("0.45359237")


def test_sixteen_ounces_equal_one_pound_exactly():
    assert to_kg(Decimal(16), "oz") == to_kg(Decimal(1), "lb")


@pytest.mark.parametrize("unit", ["kl", "t", "N", "kN", "%", "UN", "", "KG", "kg "])
def test_unverified_ambiguous_or_non_mass_units_fail_loudly(unit):
    with pytest.raises(UnsupportedUnitError):
        to_kg(Decimal(1), unit)


def test_error_is_still_a_value_error_for_older_callers():
    assert issubclass(UnsupportedUnitError, ValueError)
