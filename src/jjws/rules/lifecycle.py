"""Ruleset approval workflow (Module 05).

``DRAFT`` rulesets can be edited freely. :func:`approve_ruleset` validates and freezes one;
from then on, a rule change means creating a *new version*, never editing the approved one.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone

from jjws.rules.models import RuleSet, RuleSetStatus
from jjws.rules.validators import RuleIssue, validate_ruleset


class RuleSetInvalidError(ValueError):
    """Raised when approval is refused because validation found problems.

    Attributes:
        issues: Every problem found, ready to be translated for the operator.
    """

    def __init__(self, issues: list[RuleIssue]) -> None:
        """Keep the issues and build a readable summary."""
        super().__init__(
            f"Ruleset has {len(issues)} problem(s): "
            + "; ".join(
                f"{issue.code.value} ({issue.location} {issue.detail})".strip() for issue in issues
            )
        )
        self.issues = issues


def approve_ruleset(ruleset: RuleSet, approved_by: str, now: datetime | None = None) -> RuleSet:
    """Return an approved copy of ``ruleset``.

    Args:
        ruleset: A ``DRAFT`` ruleset.
        approved_by: Name of the responsible person (mandatory for audit).
        now: Approval time; defaults to the current UTC time.

    Raises:
        ValueError: If it is not a draft or ``approved_by`` is blank.
        RuleSetInvalidError: If validation finds any problem.
    """
    if ruleset.status is not RuleSetStatus.DRAFT:
        raise ValueError("Only a draft ruleset can be approved; create a new version instead")
    if not approved_by.strip():
        raise ValueError("approved_by is required")
    issues = validate_ruleset(ruleset)
    if issues:
        raise RuleSetInvalidError(issues)
    return replace(
        ruleset,
        status=RuleSetStatus.APPROVED,
        approved_by=approved_by.strip(),
        approved_at=now or datetime.now(timezone.utc),
    )
