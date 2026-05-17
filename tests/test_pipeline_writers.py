"""Day 14. End-to-end pipeline + writer tests."""
from __future__ import annotations

import csv
from pathlib import Path

import pytest
from csv_writer import write_hits_csv, write_terms_csv
from excel_writer import write_workbook
from openpyxl import load_workbook
from pipeline import analyse

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"


@pytest.fixture(params=["bond_prospectus", "fund_factsheet", "annual_report", "earnings_call"])
def sample_text(request) -> tuple[str, str]:
    sid = request.param
    text = (SAMPLE_DIR / f"sample_{sid}.txt").read_text(encoding="utf-8")
    return sid, text


def test_pipeline_runs_each_sample(sample_text):
    sid, text = sample_text
    res = analyse(text, skip_ai=True, render_charts=False)
    assert res.run_id
    assert len(res.hits) > 0


def test_pipeline_with_charts(tmp_path):
    text = (SAMPLE_DIR / "sample_bond_prospectus.txt").read_text(encoding="utf-8")
    analyse(text, skip_ai=True, render_charts=True, run_id="testchart14")
    chart_root = Path(__file__).resolve().parent.parent / "outputs" / "charts" / "testchart14"
    for name in ("category_mix.png", "density.png"):
        f = chart_root / name
        assert f.is_file(), f"missing {name}"
        assert f.stat().st_size > 200


def test_skip_ai_uses_fallback():
    text = (SAMPLE_DIR / "sample_fund_factsheet.txt").read_text(encoding="utf-8")
    res = analyse(text, skip_ai=True, render_charts=False)
    assert res.explainer.source == "fallback"
    assert res.explainer.summary


def test_doc_type_override():
    text = (SAMPLE_DIR / "sample_bond_prospectus.txt").read_text(encoding="utf-8")
    res = analyse(text, doc_type_override="research_note", skip_ai=True, render_charts=False)
    assert res.doc_type.doc_type == "research_note"
    assert res.doc_type.confidence == 1.0


def test_to_dict_round_trip():
    text = (SAMPLE_DIR / "sample_annual_report.txt").read_text(encoding="utf-8")
    d = analyse(text, skip_ai=True, render_charts=False).to_dict()
    for k in ("run_id", "doc_type", "hits", "category_counts",
              "explainer", "text", "word_count", "density"):
        assert k in d


def test_workbook_five_sheets(tmp_path):
    text = (SAMPLE_DIR / "sample_bond_prospectus.txt").read_text(encoding="utf-8")
    res = analyse(text, skip_ai=True, render_charts=False)
    out = write_workbook(res.to_dict(), tmp_path)
    wb = load_workbook(out)
    assert wb.sheetnames == [
        "Summary", "Glossary", "Hits", "Rewrites", "New Jargon",
    ]


def test_terms_csv_round_trip(tmp_path):
    text = (SAMPLE_DIR / "sample_annual_report.txt").read_text(encoding="utf-8")
    res = analyse(text, skip_ai=True, render_charts=False)
    out = write_terms_csv(res.to_dict(), tmp_path)
    rows = list(csv.reader(out.read_text(encoding="utf-8-sig").splitlines()))
    assert rows[0] == [
        "code", "term", "category", "occurrences",
        "plain_english", "worked_example",
    ]
    assert len(rows) > 1


def test_hits_csv_round_trip(tmp_path):
    text = (SAMPLE_DIR / "sample_earnings_call.txt").read_text(encoding="utf-8")
    res = analyse(text, skip_ai=True, render_charts=False)
    out = write_hits_csv(res.to_dict(), tmp_path)
    rows = list(csv.reader(out.read_text(encoding="utf-8-sig").splitlines()))
    assert rows[0] == [
        "code", "term", "surface", "category", "start", "end", "snippet",
    ]


def test_empty_text_returns_zero_hits():
    res = analyse("", skip_ai=True, render_charts=False)
    assert res.hits == []
    assert res.density is None


def test_density_per_sample_is_reasonable():
    """All four bundled samples should have a non-trivial density."""
    for sid in ("bond_prospectus", "fund_factsheet", "annual_report", "earnings_call"):
        text = (SAMPLE_DIR / f"sample_{sid}.txt").read_text(encoding="utf-8")
        res = analyse(text, skip_ai=True, render_charts=False)
        assert res.density is not None
        assert res.density >= 1.0   # at least 1 jargon hit per 100 words
