from decimal import Decimal
import pytest
from jjws.weighing.unit_converter import to_kg


def test_grams_to_kg():
    assert to_kg(Decimal("500"), "g") == Decimal("0.500")


def test_unknown_unit_fails():
    with pytest.raises(ValueError):
        to_kg(Decimal("1"), "kl")
