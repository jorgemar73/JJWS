import pytest

from jjws.competitors.models import Competitor, Registration
from jjws.competitors.search import (
    RegistrationEntry,
    name_score,
    normalize_identifier,
    normalize_text,
    search_entries,
)


def entry(uid, first, last, *, doc=None, code=None, category="Youth F", weight_class="Up to 52"):
    competitor = Competitor(
        id=uid,
        registration_code=code or f"R-{uid}",
        first_name=first,
        last_name=last,
        document_id=doc,
    )
    registration = Registration(f"reg-{uid}", uid, "t1", category, weight_class)
    return RegistrationEntry(competitor, registration)


@pytest.fixture
def entries():
    return [
        entry("1", "María José", "Pérez Gómez", doc="1.098.765.432", code="AJP-0001"),
        entry(
            "2",
            "Maria",
            "Perez",
            doc="52123456",
            code="AJP-0002",
            category="Adult F",
            weight_class="Up to 57",
        ),
        entry("3", "Juan Camilo", "Peña Ríos", doc="80111222", code="AJP-0003"),
        entry("4", "Esteban", "Martínez Capella", doc="1001", code="AJP-0004"),
        entry("5", "Estefanía", "Martínez", doc="1002", code="AJP-0005"),
    ]


def names(results):
    return [r.entry.competitor.id for r in results]


# ------------------------------------------------------------- normalisation
def test_text_normalisation_ignores_accents_case_and_punctuation():
    assert normalize_text("  PÉREZ-Gómez,  Ñandú ") == "perez gomez nandu"


def test_identifier_normalisation_ignores_dots_dashes_and_spaces():
    assert normalize_identifier("1.098.765-432 ") == normalize_identifier("1098765432")


# ------------------------------------------------------------ identifiers first
@pytest.mark.parametrize("typed", ["1098765432", "1.098.765.432", "1 098 765 432"])
def test_the_identity_document_finds_exactly_one_athlete_however_it_is_typed(entries, typed):
    result = search_entries(entries, typed)
    assert names(result) == ["1"]
    assert result[0].exact_id
    assert result[0].score == 1.0


def test_the_registration_code_is_also_an_identifier(entries):
    assert names(search_entries(entries, "ajp-0003")) == ["3"]


def test_an_identifier_hit_hides_name_matches(entries):
    entries.append(entry("6", "1098765432", "Homonimo", doc="999"))
    assert names(search_entries(entries, "1098765432")) == ["1"]


# --------------------------------------------------------------- name search
def test_accents_case_and_word_order_do_not_matter(entries):
    assert names(search_entries(entries, "gomez PEREZ maria jose"))[0] == "1"


def test_a_typing_mistake_still_finds_the_athlete(entries):
    assert names(search_entries(entries, "Martines Capela")) == ["4"]


def test_a_single_surname_matches_and_second_surname_is_optional(entries):
    assert names(search_entries(entries, "Camilo Pena")) == ["3"]


def test_homonyms_are_all_listed_so_the_referee_can_choose(entries):
    assert set(names(search_entries(entries, "maria perez"))) == {"1", "2"}


def test_the_closest_name_comes_first(entries):
    assert names(search_entries(entries, "maria perez"))[0] == "2"  # fewer unmatched words


def test_a_homonym_is_removed_by_filtering_the_category_or_class(entries):
    assert names(search_entries(entries, "maria perez", category_name="Adult F")) == ["2"]
    assert names(search_entries(entries, "maria perez", weight_class_name="Up to 52")) == ["1"]


def test_every_typed_word_must_match(entries):
    assert search_entries(entries, "maria zapata") == []


def test_one_name_word_cannot_match_two_typed_words(entries):
    assert search_entries(entries, "perez perez perez") == []


def test_prefixes_find_athletes_while_typing(entries):
    assert names(search_entries(entries, "mart cap")) == ["4"]


def test_blank_query_and_no_hits_return_nothing(entries):
    assert search_entries(entries, "   ") == []
    assert search_entries(entries, "zzzzzz") == []


def test_limit_and_min_score_are_respected(entries):
    assert len(search_entries(entries, "ma", limit=1)) == 1
    assert search_entries(entries, "Martines", min_score=0.99) == []
    with pytest.raises(ValueError, match="at least 1"):
        search_entries(entries, "maria", limit=0)


def test_results_are_deterministic(entries):
    assert names(search_entries(entries, "mar")) == names(
        search_entries(list(reversed(entries)), "mar")
    )


@pytest.mark.parametrize(
    ("query", "name", "positive"),
    [
        ("ana", "Ana Torres", True),
        ("anna", "Ana Torres", True),
        ("pedro", "Ana Torres", False),
        ("", "Ana Torres", False),
    ],
)
def test_name_score_basics(query, name, positive):
    assert (name_score(query, name) > 0) is positive


def test_identifiers_never_appear_in_the_repr_of_athletes(entries):
    assert "1098765432" not in repr(entries[0].competitor)
    assert "1.098.765.432" not in repr(entries[0].competitor)
