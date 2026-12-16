"""Operator-facing messages in Spanish (default) and English.

Code, logs and documentation stay in English; only text shown to the operator is translated.
Messages are looked up by a stable key (an enum member), never by the English sentence, so
wording can change without touching callers. The completeness test fails if a new
:class:`~jjws.weighing.weighing_service.RejectionReason` has no translation.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final

from jjws.config import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES
from jjws.rules.validators import RuleIssue, RuleIssueCode
from jjws.rules.weigh_in_verdict import DeclaredClassCheck, DeclaredClassVerdict
from jjws.weighing.weighing_service import RejectionReason

REJECTION_MESSAGES: Final[Mapping[str, Mapping[RejectionReason, str]]] = {
    "es": {
        RejectionReason.MOTION: (
            "La báscula detecta movimiento. Espere a que el peso se estabilice."
        ),
        RejectionReason.OVERLOAD: "Sobrecarga: la báscula está por encima de su capacidad.",
        RejectionReason.UNDERLOAD: "Subcarga: el peso está por debajo del mínimo medible.",
        RejectionReason.STATUS_NOT_STABLE: "El peso aún no es estable.",
        RejectionReason.UNIT_NOT_ALLOWED: (
            "La unidad del indicador no está permitida en este evento."
        ),
        RejectionReason.WEIGHT_TYPE_NOT_ALLOWED: (
            "El indicador envía un tipo de peso no permitido (¿tara activa?). Use peso bruto."
        ),
        RejectionReason.NON_POSITIVE_WEIGHT: "No hay un peso válido sobre la báscula.",
    },
    "en": {
        RejectionReason.MOTION: "The scale detects motion. Wait for the weight to settle.",
        RejectionReason.OVERLOAD: "Overload: the scale is above its capacity.",
        RejectionReason.UNDERLOAD: ("Underload: the weight is below the minimum measurable value."),
        RejectionReason.STATUS_NOT_STABLE: "The weight is not stable yet.",
        RejectionReason.UNIT_NOT_ALLOWED: "The indicator unit is not allowed for this event.",
        RejectionReason.WEIGHT_TYPE_NOT_ALLOWED: (
            "The indicator sends a weight type that is not allowed (tare active?). "
            "Use gross weight."
        ),
        RejectionReason.NON_POSITIVE_WEIGHT: "There is no valid weight on the scale.",
    },
}


def describe_rejection(reason: RejectionReason, language: str = DEFAULT_LANGUAGE) -> str:
    """Return the operator message for ``reason`` in ``language``.

    Args:
        reason: Why a reading was refused.
        language: ``"es"`` or ``"en"``.

    Raises:
        ValueError: If ``language`` is not supported.
    """
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language {language!r}; use one of {SUPPORTED_LANGUAGES}")
    return REJECTION_MESSAGES[language][reason]


ISSUE_MESSAGES: Final[Mapping[str, Mapping[RuleIssueCode, str]]] = {
    "es": {
        RuleIssueCode.MISSING_METADATA: "Falta un dato obligatorio de las reglas: {detail}.",
        RuleIssueCode.UNSUPPORTED_UNIT: "La unidad '{detail}' no está soportada (use kg o lb).",
        RuleIssueCode.INVALID_DECIMALS_SETTING: "Cantidad de decimales no válida: {detail}.",
        RuleIssueCode.NO_CATEGORIES: "Las reglas no tienen ninguna categoría.",
        RuleIssueCode.DUPLICATE_CATEGORY_NAME: "El nombre de {location} está vacío o repetido.",
        RuleIssueCode.NO_WEIGHT_CLASSES: "La {location} no tiene categorías de peso.",
        RuleIssueCode.DUPLICATE_CLASS_NAME: "En {location} el nombre '{detail}' está repetido.",
        RuleIssueCode.INVALID_LIMIT: "En {location} el límite '{detail}' no es válido.",
        RuleIssueCode.LIMIT_TOO_MANY_DECIMALS: (
            "En {location} el límite {detail} tiene más decimales de los permitidos."
        ),
        RuleIssueCode.LIMITS_NOT_ASCENDING: (
            "En {location} el límite {detail} no es mayor que el anterior."
        ),
        RuleIssueCode.OPEN_CLASS_NOT_LAST: (
            "En {location} la categoría sin límite '{detail}' debe ser la última."
        ),
        RuleIssueCode.INVALID_MINIMUM_WEIGHT: (
            "En {location} el peso mínimo '{detail}' no es válido."
        ),
        RuleIssueCode.INVALID_AGE_RANGE: "En {location} el rango de edad '{detail}' no es válido.",
        RuleIssueCode.INVALID_SEX: "En {location} el sexo '{detail}' no es válido.",
        RuleIssueCode.INVALID_MODALITY: "En {location} la modalidad '{detail}' no es válida.",
        RuleIssueCode.OVERLAPPING_CATEGORIES: (
            "La {location} se cruza con la categoría '{detail}': un atleta podría caer en ambas."
        ),
    },
    "en": {
        RuleIssueCode.MISSING_METADATA: "A required ruleset field is missing: {detail}.",
        RuleIssueCode.UNSUPPORTED_UNIT: "Unit '{detail}' is not supported (use kg or lb).",
        RuleIssueCode.INVALID_DECIMALS_SETTING: "Invalid number of decimals: {detail}.",
        RuleIssueCode.NO_CATEGORIES: "The ruleset has no categories.",
        RuleIssueCode.DUPLICATE_CATEGORY_NAME: "The name of {location} is empty or repeated.",
        RuleIssueCode.NO_WEIGHT_CLASSES: "The {location} has no weight classes.",
        RuleIssueCode.DUPLICATE_CLASS_NAME: "In {location} the name '{detail}' is repeated.",
        RuleIssueCode.INVALID_LIMIT: "In {location} the limit '{detail}' is not valid.",
        RuleIssueCode.LIMIT_TOO_MANY_DECIMALS: (
            "In {location} the limit {detail} has more decimals than allowed."
        ),
        RuleIssueCode.LIMITS_NOT_ASCENDING: (
            "In {location} the limit {detail} is not greater than the previous one."
        ),
        RuleIssueCode.OPEN_CLASS_NOT_LAST: (
            "In {location} the open-ended class '{detail}' must be the last one."
        ),
        RuleIssueCode.INVALID_MINIMUM_WEIGHT: (
            "In {location} the minimum weight '{detail}' is invalid."
        ),
        RuleIssueCode.INVALID_AGE_RANGE: "In {location} the age range '{detail}' is invalid.",
        RuleIssueCode.INVALID_SEX: "In {location} the sex '{detail}' is invalid.",
        RuleIssueCode.INVALID_MODALITY: "In {location} the modality '{detail}' is invalid.",
        RuleIssueCode.OVERLAPPING_CATEGORIES: (
            "The {location} overlaps with category '{detail}': an athlete could fit in both."
        ),
    },
}


def describe_issue(issue: RuleIssue, language: str = DEFAULT_LANGUAGE) -> str:
    """Return the operator message for a ruleset validation ``issue``.

    Raises:
        ValueError: If ``language`` is not supported.
    """
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language {language!r}; use one of {SUPPORTED_LANGUAGES}")
    template = ISSUE_MESSAGES[language][issue.code]
    return template.format(location=issue.location, detail=issue.detail)


VERDICT_MESSAGES: Final[Mapping[str, Mapping[DeclaredClassVerdict, str]]] = {
    "es": {
        DeclaredClassVerdict.WITHIN_DECLARED: (
            "Dentro de la categoría de peso inscrita ({declared})."
        ),
        DeclaredClassVerdict.OVER_NEEDS_REVIEW: (
            "Excede el límite de {declared} por {excess} {unit}. Decisión de los árbitros "
            "con los entrenadores; el atleta puede intentar un nuevo pesaje."
        ),
        DeclaredClassVerdict.OVER_MOVE_UP: (
            "Excede el límite de {declared} por {excess} {unit}. Pasa a la categoría {actual}."
        ),
    },
    "en": {
        DeclaredClassVerdict.WITHIN_DECLARED: "Within the registered weight class ({declared}).",
        DeclaredClassVerdict.OVER_NEEDS_REVIEW: (
            "Over the {declared} limit by {excess} {unit}. Referees decide with the coaches; "
            "the athlete may try another weigh-in."
        ),
        DeclaredClassVerdict.OVER_MOVE_UP: (
            "Over the {declared} limit by {excess} {unit}. Moves to class {actual}."
        ),
    },
}


def describe_verdict(check: DeclaredClassCheck, language: str = DEFAULT_LANGUAGE) -> str:
    """Return the operator message for a declared-class ``check``.

    Raises:
        ValueError: If ``language`` is not supported.
    """
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language {language!r}; use one of {SUPPORTED_LANGUAGES}")
    return VERDICT_MESSAGES[language][check.verdict].format(
        declared=check.declared_class,
        actual=check.actual_class or "-",
        excess=check.excess,
        unit=check.unit,
    )
