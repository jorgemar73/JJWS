"""Tolerant search of registered athletes (Module 04).

The weigh-in referee must find the right athlete quickly. Searching a federation database by name
alone fails in practice: typing mistakes, accents (``Pérez`` vs ``Perez``), the name order on the
identity document differing from the registration, and homonyms in different categories. This
module therefore:

1. looks first for an **exact identifier** (identity document or registration code, ignoring
   dots, dashes and spaces): an identifier is unique, so a hit returns that athlete alone;
2. otherwise ranks names with an accent-, case- and order-insensitive comparison that tolerates
   small typing errors, and lets the caller narrow by category and weight class so homonyms in
   other categories disappear.

Pure functions over in-memory data. The database layer will pre-filter candidates and reuse them.
Identifiers are never logged or echoed in errors.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Final

from jjws.competitors.models import Competitor, Registration

MIN_TOKEN_SIMILARITY: Final = 0.75
"""Minimum similarity for two words to count as the same word with a typing mistake."""

DEFAULT_MIN_SCORE: Final = 0.75
DEFAULT_LIMIT: Final = 10
_PREFIX_SCORE: Final = 0.9


@dataclass(frozen=True, slots=True)
class RegistrationEntry:
    """An athlete together with the registration being weighed."""

    competitor: Competitor
    registration: Registration


@dataclass(frozen=True, slots=True)
class SearchResult:
    """One search hit.

    Attributes:
        entry: The matching athlete and registration.
        score: 1.0 for an identifier hit, otherwise the name similarity (0 to 1).
        exact_id: Whether the athlete was found by identifier.
    """

    entry: RegistrationEntry
    score: float
    exact_id: bool


def normalize_text(text: str) -> str:
    """Lower-case, remove accents and punctuation, and collapse spaces."""
    decomposed = unicodedata.normalize("NFKD", text)
    unaccented = "".join(char for char in decomposed if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", unaccented.casefold()).strip()


def normalize_identifier(text: str) -> str:
    """Normalise an identifier: drop spaces, dots and dashes and lower-case it."""
    return re.sub(r"[\s.\-]", "", text).casefold()


def _token_score(query_token: str, candidate_token: str) -> float:
    if query_token == candidate_token:
        return 1.0
    if len(query_token) >= 2 and candidate_token.startswith(query_token):
        return _PREFIX_SCORE
    ratio = SequenceMatcher(None, query_token, candidate_token).ratio()
    return ratio if ratio >= MIN_TOKEN_SIMILARITY else 0.0


def name_score(query: str, full_name: str) -> float:
    """Similarity between a typed ``query`` and ``full_name`` (0 to 1, order-insensitive).

    Every word typed must match a different word of the name (exactly, as a prefix, or with a small
    typing error); otherwise the score is 0. Extra words in the name (second surname) are allowed.
    """
    query_tokens = normalize_text(query).split()
    candidate_tokens = normalize_text(full_name).split()
    if not query_tokens or len(query_tokens) > len(candidate_tokens):
        return 0.0

    available = list(candidate_tokens)
    total = 0.0
    for token in query_tokens:
        scored = [(_token_score(token, other), index) for index, other in enumerate(available)]
        best_score, best_index = max(scored)
        if best_score == 0.0:
            return 0.0
        total += best_score
        del available[best_index]
    return total / len(query_tokens)


def search_entries(
    entries: Iterable[RegistrationEntry],
    query: str,
    *,
    category_name: str | None = None,
    weight_class_name: str | None = None,
    limit: int = DEFAULT_LIMIT,
    min_score: float = DEFAULT_MIN_SCORE,
) -> list[SearchResult]:
    """Find athletes by identifier or by (approximate) name.

    Args:
        entries: Registrations of the tournament being weighed.
        query: What the referee typed or scanned.
        category_name: Keep only this declared category, if given.
        weight_class_name: Keep only this declared weight class, if given.
        limit: Maximum number of results (at least 1).
        min_score: Minimum name similarity for a name hit.

    Returns:
        Results ordered by score, then by fewer unmatched name words, then alphabetically,
        so the order is deterministic. Empty for a blank query.

    Raises:
        ValueError: If ``limit`` is less than 1.
    """
    if limit < 1:
        raise ValueError("limit must be at least 1")
    if not query.strip():
        return []

    candidates = [
        entry
        for entry in entries
        if (category_name is None or entry.registration.category_name == category_name)
        and (weight_class_name is None or entry.registration.weight_class_name == weight_class_name)
    ]

    wanted_id = normalize_identifier(query)
    id_hits = [
        SearchResult(entry, 1.0, exact_id=True)
        for entry in candidates
        if wanted_id
        and wanted_id
        in {
            normalize_identifier(value)
            for value in (entry.competitor.document_id, entry.competitor.registration_code)
            if value
        }
    ]
    if id_hits:
        return id_hits[:limit]

    name_hits: list[tuple[float, int, str, RegistrationEntry]] = []
    for entry in candidates:
        full_name = entry.competitor.full_name
        score = name_score(query, full_name)
        if score >= min_score:
            extra_words = len(normalize_text(full_name).split()) - len(
                normalize_text(query).split()
            )
            name_hits.append((score, extra_words, normalize_text(full_name), entry))
    name_hits.sort(key=lambda hit: (-hit[0], hit[1], hit[2]))
    return [SearchResult(entry, score, exact_id=False) for score, _, _, entry in name_hits[:limit]]
