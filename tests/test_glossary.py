"""Day 14. Glossary integrity tests."""
from __future__ import annotations

import pytest
from glossary import (
    CATEGORIES,
    GLOSSARY,
    all_surface_forms,
    all_terms,
    by_category,
    by_code,
    by_surface_form,
)


def test_glossary_not_empty():
    assert len(GLOSSARY) >= 50


def test_codes_unique():
    codes = [e.code for e in GLOSSARY]
    assert len(codes) == len(set(codes))


def test_categories_in_whitelist():
    for e in GLOSSARY:
        assert e.category in CATEGORIES, f"{e.code} -> {e.category}"


def test_surface_forms_unique_globally():
    """Two different glossary entries cannot share a surface form."""
    pairs = all_surface_forms()
    forms_seen: dict[str, str] = {}
    for f, code in pairs:
        f_lc = f.lower()
        if f_lc in forms_seen and forms_seen[f_lc] != code:
            pytest.fail(
                f"surface form {f!r} maps to both {forms_seen[f_lc]!r} and {code!r}"
            )
        forms_seen[f_lc] = code


def test_by_code_lookup():
    e = by_code("yield")
    assert e is not None
    assert e.term == "yield"


def test_by_surface_form_case_insensitive():
    e1 = by_surface_form("EBITDA")
    e2 = by_surface_form("ebitda")
    assert e1 is not None
    assert e1 is e2


def test_alias_lookup():
    e = by_surface_form("Yield to Maturity")
    assert e is not None
    assert e.code == "yield"


def test_surface_forms_sorted_longest_first():
    pairs = all_surface_forms()
    # Multi-word forms should appear before single-word forms
    seen_short = False
    for f, _ in pairs:
        if len(f) <= 5:
            seen_short = True
        elif seen_short:
            # We should not encounter a long form after a short one if
            # sort is correct (longest first).
            pytest.fail(f"{f!r} appears after a shorter form; sort is wrong")


def test_definitions_non_empty():
    for e in GLOSSARY:
        assert e.definition.strip(), f"{e.code} has empty definition"
        assert e.worked_example.strip(), f"{e.code} has empty worked_example"


def test_by_category_returns_only_that_category():
    for cat in CATEGORIES:
        for e in by_category(cat):
            assert e.category == cat


def test_each_category_has_at_least_one_entry():
    for cat in CATEGORIES:
        assert by_category(cat), f"category {cat} has no entries"
