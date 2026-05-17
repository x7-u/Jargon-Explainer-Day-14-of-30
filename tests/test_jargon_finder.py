"""Day 14. Jargon finder tests."""
from __future__ import annotations

from jargon_finder import (
    category_counts,
    find_terms,
    jargon_density,
    matched_entries,
    unique_codes,
)


def test_finds_simple_terms():
    text = "EBITDA fell sharply, but the EBIT margin improved."
    hits = find_terms(text)
    codes = [h.code for h in hits]
    assert "ebitda" in codes
    assert "ebit" in codes


def test_match_is_case_insensitive():
    text = "ebitda margins improved while EBITDA growth slowed."
    hits = find_terms(text)
    assert len(hits) == 2
    assert all(h.code == "ebitda" for h in hits)


def test_multi_word_form_beats_single():
    """'yield to maturity' should match as a single hit, not as 'yield' + ..."""
    text = "Estimated yield to maturity at the offer price is 5.36%."
    hits = find_terms(text)
    surfaces = [h.surface.lower() for h in hits]
    assert any("yield to maturity" in s for s in surfaces)
    # Should not also have a separate 'yield' span for the same spot
    yield_only = [h for h in hits if h.surface.lower() == "yield"]
    ytm_only = [h for h in hits if h.surface.lower() == "yield to maturity"]
    # If 'yield to maturity' is matched, the bare 'yield' should not cover the same span
    if ytm_only and yield_only:
        for ytm in ytm_only:
            for y in yield_only:
                assert not (ytm.start <= y.start < ytm.end), (
                    "single 'yield' match overlapping with 'yield to maturity'"
                )


def test_word_boundaries_respected():
    # 'roe' should not match inside 'recoverable'
    text = "The recoverable amount is determined per IAS 36."
    hits = find_terms(text)
    assert all(h.code != "roe" for h in hits)


def test_empty_text_returns_no_hits():
    assert find_terms("") == []


def test_unique_codes_first_occurrence_order():
    text = "EBITDA, then EBIT, then EBITDA again."
    hits = find_terms(text)
    codes = unique_codes(hits)
    assert codes == ["ebitda", "ebit"]


def test_category_counts_sums_match_total():
    text = ("EBITDA grew. EBIT margin improved. The yield curve was inverted. "
            "Our debt-to-equity rose. NPV was positive.")
    hits = find_terms(text)
    counts = category_counts(hits)
    assert sum(counts.values()) == len(hits)


def test_density_per_100_words():
    text = "EBITDA " * 10 + "and other words filling space" * 3
    hits = find_terms(text)
    density = jargon_density(text, hits)
    assert density is not None
    assert density > 0


def test_matched_entries_distinct_in_first_occurrence_order():
    text = "EBITDA grew. EBIT improved. Then EBITDA again."
    hits = find_terms(text)
    entries = matched_entries(hits)
    assert [e.code for e in entries] == ["ebitda", "ebit"]


def test_context_window_clipped_to_text_bounds():
    text = "EBITDA"   # term right at the start with no surrounding text
    hits = find_terms(text)
    assert hits
    h = hits[0]
    assert h.context_before == ""
    assert h.context_after == ""


def test_punctuation_does_not_block_match():
    text = "EBITDA, EBIT;"
    hits = find_terms(text)
    codes = [h.code for h in hits]
    assert "ebitda" in codes
    assert "ebit" in codes
