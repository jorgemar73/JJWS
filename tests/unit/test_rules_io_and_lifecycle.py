import json
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal
from importlib import resources
from pathlib import Path

import pytest

from jjws.rules.lifecycle import RuleSetInvalidError, approve_ruleset
from jjws.rules.models import AgeBasis, RuleSetStatus
from jjws.rules.ruleset_io import (
    RuleSetFormatError,
    RuleSetMetadata,
    content_hash,
    load_ruleset,
    read_ruleset_csv,
    ruleset_from_csv,
    ruleset_from_dict,
    ruleset_to_dict,
    save_ruleset,
)
from jjws.rules.validators import validate_ruleset

META = RuleSetMetadata("csv-test", "1", "Federation", "table from the federation, 2026-12")
HEADER = "category,sex,age_min,age_max,belts,modality,class_name,upper_limit"


# ---------------------------------------------------------------------- JSON
def test_dict_round_trip_preserves_everything(ruleset_factory):
    original = ruleset_factory(effective_date=date(2026, 12, 1))
    assert ruleset_from_dict(ruleset_to_dict(original)) == original


def test_file_round_trip_and_decimals_are_written_as_strings(ruleset_factory, tmp_path):
    path = tmp_path / "nested" / "rules.json"
    original = ruleset_factory()
    save_ruleset(original, path)
    assert load_ruleset(path) == original
    classes = json.loads(path.read_text(encoding="utf-8"))["categories"][0]["classes"]
    assert classes[0]["upper_limit"] == "48.00"


def test_decimal_text_is_kept_exactly(ruleset_factory):
    data = ruleset_to_dict(ruleset_factory())
    assert ruleset_from_dict(data).categories[0].classes[0].upper_limit == Decimal("48.00")
    assert str(ruleset_from_dict(data).categories[0].classes[0].upper_limit) == "48.00"


@pytest.mark.parametrize("bad", [48.0, True, "4e1", "48,5", "abc", "-3", ""])
def test_limits_that_are_not_plain_decimal_strings_are_rejected(ruleset_factory, bad):
    data = ruleset_to_dict(ruleset_factory())
    data["categories"][0]["classes"][0]["upper_limit"] = bad
    with pytest.raises(RuleSetFormatError):
        ruleset_from_dict(data)


def test_unsupported_schema_and_malformed_data_are_rejected(ruleset_factory):
    data = ruleset_to_dict(ruleset_factory())
    with pytest.raises(RuleSetFormatError, match="schema_version"):
        ruleset_from_dict({**data, "schema_version": 99})
    del data["categories"]
    with pytest.raises(RuleSetFormatError, match="Malformed"):
        ruleset_from_dict(data)


def test_load_rejects_broken_files(tmp_path):
    (tmp_path / "bad.json").write_text("{not json")
    (tmp_path / "list.json").write_text("[]")
    with pytest.raises(RuleSetFormatError, match="not valid JSON"):
        load_ruleset(tmp_path / "bad.json")
    with pytest.raises(RuleSetFormatError, match="JSON object"):
        load_ruleset(tmp_path / "list.json")


def test_shipped_example_ruleset_is_readable():
    path = Path(str(resources.files("jjws.rules") / "rulesets" / "local_example.json"))
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["weigh_in_attire"] == "shorts_and_shirt_without_gi"
    assert data["status"] == "EXAMPLE_NOT_APPROVED"  # never confusable with an approved ruleset


# ---------------------------------------------------------------------- hash
def test_hash_is_stable_and_ignores_approval_data(ruleset_factory):
    approved = ruleset_factory()
    draft = replace(approved, status=RuleSetStatus.DRAFT, approved_by=None, approved_at=None)
    assert content_hash(approved) == content_hash(draft)
    assert len(content_hash(approved)) == 64


def test_hash_changes_when_any_rule_changes(ruleset_factory):
    base = ruleset_factory()
    category = base.categories[0]
    moved = replace(
        category,
        classes=(replace(category.classes[0], upper_limit=Decimal("48.01")), *category.classes[1:]),
    )
    assert content_hash(replace(base, categories=(moved,))) != content_hash(base)
    assert content_hash(replace(base, version="1.1")) != content_hash(base)


# ---------------------------------------------------------------------- CSV
CSV_COMMA = f"""{HEADER}
Adult F,female,18,29,white;blue,no_gi,Up to 48,48.00
Adult F,female,18,29,white;blue,no_gi,Up to 52,52.00
Adult F,female,18,29,white;blue,no_gi,Over 52,
"""


def test_csv_with_comma_separator(ruleset_factory):
    ruleset = ruleset_from_csv(CSV_COMMA, META)
    category = ruleset.categories[0]
    assert ruleset.status is RuleSetStatus.DRAFT
    assert (category.sex, category.age_min, category.age_max) == ("female", 18, 29)
    assert category.belts == {"white", "blue"}
    assert [c.upper_limit for c in category.classes] == [Decimal("48.00"), Decimal("52.00"), None]
    assert validate_ruleset(ruleset) == []


def test_spanish_excel_csv_semicolons_decimal_comma_bom_and_aliases(tmp_path):
    text = (
        HEADER.replace(",", ";") + "\n"
        'Adulto F;Femenino;18;29;"blanca;azul";No-Gi;Hasta 48;48,00\n'
        'Adulto F;Femenino;18;29;"blanca;azul";No-Gi;Hasta 52;52,50\n'
    )
    path = tmp_path / "tabla.csv"
    path.write_text(text, encoding="utf-8-sig")  # Excel adds a BOM
    ruleset = read_ruleset_csv(path, META)
    category = ruleset.categories[0]
    assert (category.sex, category.modality) == ("female", "no_gi")
    assert category.belts == {"blanca", "azul"}
    assert [c.upper_limit for c in category.classes] == [Decimal("48.00"), Decimal("52.50")]


def test_header_order_case_and_blank_lines_do_not_matter():
    text = (
        "Upper_Limit,Class_Name,Category,SEX,Age_Min,Age_Max,Belts,Modality\n"
        "48.00,Light,Kids,,,,,\n"
        "\n"
        ",Heavy,Kids,,,,,\n"
    )
    category = ruleset_from_csv(text, META).categories[0]
    assert [c.name for c in category.classes] == ["Light", "Heavy"]
    assert (category.sex, category.belts, category.modality) == (None, frozenset(), None)


def test_two_categories_keep_their_own_attributes():
    text = (
        f"{HEADER}\n"
        "Kids,,,12,,,Light,30.00\nKids,,,12,,,Heavy,\n"
        "Adults,,13,,,,Light,60.00\nAdults,,13,,,,Heavy,\n"
    )
    ruleset = ruleset_from_csv(text, META)
    assert [(c.name, c.age_min, c.age_max) for c in ruleset.categories] == [
        ("Kids", None, 12),
        ("Adults", 13, None),
    ]
    assert validate_ruleset(ruleset) == []


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "empty"),
        (f"{HEADER}\n", "no data rows"),
        ("category,sex\nKids,male\n", "Missing CSV columns"),
        (f"{HEADER}\nKids,robot,,,,,L,10\n", "unknown sex"),
        (f"{HEADER}\nKids,,,,,boxing,L,10\n", "unknown modality"),
        (f"{HEADER}\nKids,,x,,,,L,10\n", "whole number"),
        (f"{HEADER}\nKids,,,,,,L,1e1\n", "plain decimal"),
        (f"{HEADER}\n,,,,,,L,10\n", "required"),
        (f"{HEADER}\nA,,,,,,L,10\nB,,,,,,L,10\nA,,,,,,H,\n", "contiguous"),
        (f"{HEADER}\nA,male,,,,,L,10\nA,female,,,,,H,\n", "inconsistent"),
    ],
)
def test_malformed_csv_gives_a_precise_error(text, message):
    with pytest.raises(RuleSetFormatError, match=message):
        ruleset_from_csv(text, META)


def test_csv_errors_name_the_offending_line():
    with pytest.raises(RuleSetFormatError, match="line 3"):
        ruleset_from_csv(f"{HEADER}\nA,,,,,,L,10\nA,,,,,,H,abc\n", META)


def test_imported_csv_with_wrong_data_is_caught_by_the_validator_not_silently_fixed():
    text = f"{HEADER}\nA,,,,,,Heavy,60.00\nA,,,,,,Light,48.00\n"  # descending
    issues = validate_ruleset(ruleset_from_csv(text, META))
    assert [i.code.value for i in issues] == ["limits_not_ascending"]


def test_shipped_csv_template_is_valid():
    path = Path(str(resources.files("jjws.rules") / "rulesets" / "example_template.csv"))
    ruleset = read_ruleset_csv(path, META)
    assert validate_ruleset(ruleset) == []
    assert ruleset.categories[0].name.startswith("EXAMPLE ONLY")


# ----------------------------------------------------------------- lifecycle
def test_approval_validates_freezes_and_records_who_and_when(ruleset_factory):
    draft = replace(
        ruleset_factory(), status=RuleSetStatus.DRAFT, approved_by=None, approved_at=None
    )
    moment = datetime(2026, 12, 4, 15, 0, tzinfo=timezone.utc)
    approved = approve_ruleset(draft, "  Head Referee ", now=moment)
    assert (approved.status, approved.approved_by, approved.approved_at) == (
        RuleSetStatus.APPROVED,
        "Head Referee",
        moment,
    )
    assert draft.status is RuleSetStatus.DRAFT  # the original is untouched
    assert content_hash(approved) == content_hash(draft)


def test_approval_defaults_to_utc_now(ruleset_factory):
    draft = replace(ruleset_factory(), status=RuleSetStatus.DRAFT)
    assert approve_ruleset(draft, "ref").approved_at.tzinfo is timezone.utc


def test_an_invalid_ruleset_cannot_be_approved_and_lists_every_problem(ruleset_factory):
    draft = replace(ruleset_factory(source="", weight_unit="stone"), status=RuleSetStatus.DRAFT)
    with pytest.raises(RuleSetInvalidError) as error:
        approve_ruleset(draft, "ref")
    assert len(error.value.issues) == 2


def test_only_drafts_can_be_approved_and_an_approver_is_mandatory(ruleset_factory):
    with pytest.raises(ValueError, match="new version"):
        approve_ruleset(ruleset_factory(), "ref")  # already approved
    with pytest.raises(ValueError, match="approved_by"):
        approve_ruleset(replace(ruleset_factory(), status=RuleSetStatus.DRAFT), "  ")


def test_age_basis_survives_serialisation(ruleset_factory):
    data = ruleset_to_dict(ruleset_factory(age_basis=AgeBasis.BIRTH_YEAR))
    assert ruleset_from_dict(data).age_basis is AgeBasis.BIRTH_YEAR
