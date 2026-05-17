"""Day 14. Document-type classifier tests."""
from __future__ import annotations

from pathlib import Path

from doc_type import classify

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"


def test_empty_text_is_generic():
    g = classify("")
    assert g.doc_type == "generic"
    assert g.confidence == 0.0


def test_no_matches_is_generic():
    g = classify("Just some random non-finance prose with no signal.")
    assert g.doc_type == "generic"


def test_bond_prospectus_classification():
    text = (SAMPLE_DIR / "sample_bond_prospectus.txt").read_text(encoding="utf-8")
    g = classify(text)
    assert g.doc_type == "bond_prospectus"
    assert g.confidence > 0.4


def test_fund_factsheet_classification():
    text = (SAMPLE_DIR / "sample_fund_factsheet.txt").read_text(encoding="utf-8")
    g = classify(text)
    assert g.doc_type == "fund_factsheet"
    assert g.confidence > 0.4


def test_annual_report_classification():
    text = (SAMPLE_DIR / "sample_annual_report.txt").read_text(encoding="utf-8")
    g = classify(text)
    assert g.doc_type == "annual_report"
    assert g.confidence > 0.4


def test_earnings_call_classification():
    text = (SAMPLE_DIR / "sample_earnings_call.txt").read_text(encoding="utf-8")
    g = classify(text)
    assert g.doc_type == "earnings_call"
    assert g.confidence > 0.4


def test_low_signal_falls_back_to_generic():
    # Single weak signal should not promote any class
    g = classify("They mentioned guidance once and that's it.")
    assert g.doc_type == "generic"


def test_to_dict_round_trip():
    text = (SAMPLE_DIR / "sample_annual_report.txt").read_text(encoding="utf-8")
    d = classify(text).to_dict()
    for k in ("doc_type", "label", "confidence", "scores", "matched_signals"):
        assert k in d
