"""Read and write rulesets: versioned JSON, plus CSV import for referees (Module 05).

JSON is the storage/exchange format (``schema_version`` 1). Decimals are written as *strings*
so no binary floating point ever touches a weight limit; JSON floats are rejected on read.

The CSV import exists because referees already keep category tables in spreadsheets.
Spanish-locale Excel saves CSV with ``;`` as separator and a decimal **comma**; both are
handled. Columns (header row required, any order):

``category, sex, age_min, age_max, belts, modality, class_name, upper_limit``

One row per weight class. Rows of the same category must be contiguous and repeat the same
category attributes; ``belts`` are separated by ``;`` inside the cell only when the file
is ``;`` or ``|`` (quote the cell if the file separator is ``;``); an empty ``upper_limit``
means "open-ended heaviest class".
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Final, NamedTuple

from jjws.rules.models import (
    AgeBasis,
    Category,
    CategorySelection,
    RuleSet,
    RuleSetStatus,
    WeightClassLimit,
)

SCHEMA_VERSION: Final = 1
CSV_COLUMNS: Final = (
    "category",
    "sex",
    "age_min",
    "age_max",
    "belts",
    "modality",
    "class_name",
    "upper_limit",
)

_PLAIN_DECIMAL: Final = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_SEX_ALIASES: Final = {
    "male": "male", "m": "male", "masculino": "male", "hombre": "male",
    "female": "female", "f": "female", "femenino": "female", "mujer": "female",
}  # fmt: skip
_MODALITY_ALIASES: Final = {
    "gi": "gi", "no_gi": "no_gi", "no-gi": "no_gi", "nogi": "no_gi", "no gi": "no_gi",
}  # fmt: skip
_UNTRACKED_IN_HASH: Final = ("status", "approved_by", "approved_at")


class RuleSetFormatError(ValueError):
    """Raised when a file or a row cannot be read as a ruleset."""


@dataclass(frozen=True, slots=True)
class RuleSetMetadata:
    """The data a referee supplies besides the category table (a form, in the interface)."""

    ruleset_id: str
    version: str
    organizer: str
    source: str
    weight_unit: str = "kg"
    age_basis: AgeBasis = AgeBasis.BIRTH_YEAR
    category_selection: CategorySelection = CategorySelection.AUTOMATIC
    limit_decimals: int = 2
    effective_date: date | None = None


# ------------------------------------------------------------------ helpers
def _parse_decimal(value: object, where: str) -> Decimal:
    """Parse a plain decimal from a string or int; reject floats and exotic notation."""
    if isinstance(value, (bool, float)):
        raise RuleSetFormatError(f"{where}: numbers must be strings, got {type(value).__name__}")
    text = str(value).strip()
    if not _PLAIN_DECIMAL.fullmatch(text):
        raise RuleSetFormatError(f"{where}: '{text}' is not a plain decimal number")
    return Decimal(text)


def _parse_optional_int(value: object, where: str) -> int | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    try:
        return int(str(value).strip())
    except ValueError as exc:
        raise RuleSetFormatError(f"{where}: '{value}' is not a whole number") from exc


# --------------------------------------------------------------------- JSON
def ruleset_to_dict(ruleset: RuleSet) -> dict[str, Any]:
    """Convert ``ruleset`` to plain JSON-compatible data (decimals as strings)."""
    return {
        "schema_version": SCHEMA_VERSION,
        "ruleset_id": ruleset.ruleset_id,
        "version": ruleset.version,
        "organizer": ruleset.organizer,
        "source": ruleset.source,
        "weight_unit": ruleset.weight_unit,
        "age_basis": ruleset.age_basis.value,
        "category_selection": ruleset.category_selection.value,
        "limit_decimals": ruleset.limit_decimals,
        "effective_date": ruleset.effective_date.isoformat() if ruleset.effective_date else None,
        "status": ruleset.status.value,
        "approved_by": ruleset.approved_by,
        "approved_at": ruleset.approved_at.isoformat() if ruleset.approved_at else None,
        "categories": [
            {
                "name": category.name,
                "sex": category.sex,
                "age_min": category.age_min,
                "age_max": category.age_max,
                "belts": sorted(category.belts),
                "modality": category.modality,
                "minimum_weight": str(category.minimum_weight),
                "classes": [
                    {
                        "name": limit.name,
                        "upper_limit": None
                        if limit.upper_limit is None
                        else str(limit.upper_limit),
                    }
                    for limit in category.classes
                ],
            }
            for category in ruleset.categories
        ],
    }


def ruleset_from_dict(data: dict[str, Any]) -> RuleSet:
    """Build a :class:`RuleSet` from :func:`ruleset_to_dict` data.

    Raises:
        RuleSetFormatError: Unknown schema version, missing keys or malformed values.
    """
    if data.get("schema_version") != SCHEMA_VERSION:
        raise RuleSetFormatError(f"Unsupported schema_version: {data.get('schema_version')!r}")
    try:
        categories = tuple(
            Category(
                name=item["name"],
                sex=item.get("sex"),
                age_min=_parse_optional_int(
                    item.get("age_min"), f"category {item['name']} age_min"
                ),
                age_max=_parse_optional_int(
                    item.get("age_max"), f"category {item['name']} age_max"
                ),
                belts=frozenset(str(b).lower() for b in item.get("belts", [])),
                modality=item.get("modality"),
                minimum_weight=_parse_decimal(item.get("minimum_weight", "0"), "minimum_weight"),
                classes=tuple(
                    WeightClassLimit(
                        name=cls["name"],
                        upper_limit=(
                            None
                            if cls["upper_limit"] is None
                            else _parse_decimal(cls["upper_limit"], f"class {cls['name']}")
                        ),
                    )
                    for cls in item["classes"]
                ),
            )
            for item in data["categories"]
        )
        effective = data.get("effective_date")
        approved_at = data.get("approved_at")
        return RuleSet(
            ruleset_id=data["ruleset_id"],
            version=data["version"],
            organizer=data["organizer"],
            source=data["source"],
            weight_unit=data["weight_unit"],
            age_basis=AgeBasis(data["age_basis"]),
            categories=categories,
            category_selection=CategorySelection(data.get("category_selection", "automatic")),
            limit_decimals=int(data.get("limit_decimals", 2)),
            effective_date=date.fromisoformat(effective) if effective else None,
            status=RuleSetStatus(data.get("status", "draft")),
            approved_by=data.get("approved_by"),
            approved_at=datetime.fromisoformat(approved_at) if approved_at else None,
        )
    except (KeyError, TypeError, ValueError) as exc:
        if isinstance(exc, RuleSetFormatError):
            raise
        raise RuleSetFormatError(f"Malformed ruleset data: {exc!r}") from exc


def content_hash(ruleset: RuleSet) -> str:
    """SHA-256 of the rules *content* (not of status or approval data).

    Two copies of the same rules have the same hash, so an approved ruleset can be proven
    identical on every computer. Any change to a limit, belt or age range changes it.
    """
    data = ruleset_to_dict(ruleset)
    for key in _UNTRACKED_IN_HASH:
        data.pop(key)
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def save_ruleset(ruleset: RuleSet, path: Path) -> None:
    """Write ``ruleset`` as indented UTF-8 JSON, creating parent folders."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(ruleset_to_dict(ruleset), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def load_ruleset(path: Path) -> RuleSet:
    """Read a ruleset JSON file.

    Raises:
        RuleSetFormatError: If the file is not valid JSON or not a valid ruleset.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuleSetFormatError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise RuleSetFormatError(f"{path.name} must contain a JSON object")
    return ruleset_from_dict(data)


# ---------------------------------------------------------------------- CSV
def _sniff_delimiter(header_line: str) -> str:
    counts = {sep: header_line.count(sep) for sep in (",", ";", "\t")}
    return max(counts, key=lambda sep: counts[sep])


def _split_belts(cell: str) -> frozenset[str]:
    """Split ``"white;blue"`` or ``"white|blue"`` into lower-case belt names."""
    return frozenset(part.strip().lower() for part in re.split(r"[|;]", cell) if part.strip())


def _parse_csv_rows(text: str) -> list[tuple[int, dict[str, str]]]:
    lines = text.lstrip("\ufeff").splitlines()
    if not lines:
        raise RuleSetFormatError("The CSV file is empty")
    delimiter = _sniff_delimiter(lines[0])
    reader = csv.DictReader(io.StringIO("\n".join(lines)), delimiter=delimiter)
    headers = [h.strip().lower() for h in (reader.fieldnames or [])]
    missing = [c for c in CSV_COLUMNS if c not in headers]
    if missing:
        raise RuleSetFormatError(f"Missing CSV columns: {', '.join(missing)}")
    reader.fieldnames = headers

    rows: list[tuple[int, dict[str, str]]] = []
    for row in reader:
        cleaned = {k: (v or "").strip() for k, v in row.items() if k is not None}
        if any(cleaned.values()):
            cleaned["_delimiter"] = delimiter
            rows.append((reader.line_num, cleaned))
    if not rows:
        raise RuleSetFormatError("The CSV file has a header but no data rows")
    return rows


class _CategoryAttributes(NamedTuple):
    """The per-category columns, compared across rows to detect contradictions."""

    sex: str | None
    age_min: int | None
    age_max: int | None
    belts: frozenset[str]
    modality: str | None


def _category_attributes(row: dict[str, str], line: int) -> _CategoryAttributes:
    where = f"line {line}"
    sex_text = row["sex"].lower()
    modality_text = row["modality"].lower()
    if sex_text and sex_text not in _SEX_ALIASES:
        raise RuleSetFormatError(f"{where}: unknown sex '{row['sex']}'")
    if modality_text and modality_text not in _MODALITY_ALIASES:
        raise RuleSetFormatError(f"{where}: unknown modality '{row['modality']}'")
    return _CategoryAttributes(
        sex=_SEX_ALIASES.get(sex_text),
        age_min=_parse_optional_int(row["age_min"], f"{where} age_min"),
        age_max=_parse_optional_int(row["age_max"], f"{where} age_max"),
        belts=_split_belts(row["belts"]),
        modality=_MODALITY_ALIASES.get(modality_text),
    )


def ruleset_from_csv(text: str, metadata: RuleSetMetadata) -> RuleSet:
    """Build a **draft** ruleset from a category table in CSV form.

    The result is not trusted: run :func:`jjws.rules.validators.validate_ruleset` and show the
    issues to the referee before approving.

    Raises:
        RuleSetFormatError: Missing columns, malformed numbers, or a category whose rows
            disagree or are not contiguous.
    """
    grouped: dict[str, tuple[_CategoryAttributes, list[WeightClassLimit]]] = {}
    previous_name: str | None = None
    for line, row in _parse_csv_rows(text):
        name = row["category"]
        if not name or not row["class_name"]:
            raise RuleSetFormatError(f"line {line}: 'category' and 'class_name' are required")
        attributes = _category_attributes(row, line)
        if name in grouped:
            if previous_name != name:
                raise RuleSetFormatError(f"line {line}: rows of '{name}' must be contiguous")
            if grouped[name][0] != attributes:
                raise RuleSetFormatError(f"line {line}: '{name}' has inconsistent attributes")
        else:
            grouped[name] = (attributes, [])
        previous_name = name

        limit_text = row["upper_limit"]
        if row["_delimiter"] != ",":
            limit_text = limit_text.replace(",", ".")  # Spanish-locale decimal comma
        upper = _parse_decimal(limit_text, f"line {line} upper_limit") if limit_text else None
        grouped[name][1].append(WeightClassLimit(row["class_name"], upper))

    categories = tuple(
        Category(
            name=name,
            classes=tuple(classes),
            sex=attrs.sex,
            age_min=attrs.age_min,
            age_max=attrs.age_max,
            belts=attrs.belts,
            modality=attrs.modality,
        )
        for name, (attrs, classes) in grouped.items()
    )
    return RuleSet(
        ruleset_id=metadata.ruleset_id,
        version=metadata.version,
        organizer=metadata.organizer,
        source=metadata.source,
        weight_unit=metadata.weight_unit,
        age_basis=metadata.age_basis,
        categories=categories,
        category_selection=metadata.category_selection,
        limit_decimals=metadata.limit_decimals,
        effective_date=metadata.effective_date,
    )


def read_ruleset_csv(path: Path, metadata: RuleSetMetadata) -> RuleSet:
    """Read a CSV file (UTF-8, with or without Excel's BOM) into a draft ruleset."""
    return ruleset_from_csv(path.read_text(encoding="utf-8-sig"), metadata)
