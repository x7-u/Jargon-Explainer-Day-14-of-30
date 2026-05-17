"""Day 14. Pipeline orchestrator for the jargon explainer.

  analyse(text, *, doc_type_override=None, skip_ai=False, render_charts=True)

Returns AnalysisResult with everything the UI + writers need:
  - text          original input text
  - word_count    integer
  - density       jargon hits per 100 words (or None)
  - doc_type      DocTypeGuess.to_dict()
  - hits          list of JargonHit.to_dict(), source-ordered
  - explainer     ExplainerResult.to_dict() (explanations + rewrites + new jargon + summary)
  - charts        {"category_mix": "/api/charts/<rid>/category_mix.png", ...}
  - category_counts {category: int}
"""
from __future__ import annotations

import logging
import re
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from ai_explainer import ExplainerResult, explain
from chart import render_category_mix, render_density
from doc_type import DOC_TYPE_LABELS, DocTypeGuess, classify
from jargon_finder import (
    JargonHit,
    category_counts,
    find_terms,
    jargon_density,
)

log = logging.getLogger(__name__)

HERE = Path(__file__).resolve().parent
CHART_ROOT = HERE / "outputs" / "charts"


@dataclass
class AnalysisResult:
    run_id: str
    elapsed_ms: int
    text: str
    word_count: int
    density: float | None
    doc_type: DocTypeGuess
    hits: list[JargonHit]
    category_counts: dict[str, int]
    explainer: ExplainerResult
    charts: dict[str, str] = field(default_factory=dict)
    chart_paths: dict[str, Path] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "run_id": self.run_id,
            "elapsed_ms": self.elapsed_ms,
            "text": self.text,
            "word_count": self.word_count,
            "density": self.density,
            "doc_type": self.doc_type.to_dict(),
            "hits": [h.to_dict() for h in self.hits],
            "category_counts": dict(self.category_counts),
            "explainer": self.explainer.to_dict(),
            "charts": dict(self.charts),
        }


def _build_run_id() -> str:
    return uuid.uuid4().hex[:12]


def _word_count(text: str) -> int:
    return len(re.findall(r"\b[\w']+\b", text or ""))


def _resolve_doc_type(text: str, override: str | None) -> DocTypeGuess:
    if override:
        ov = override.strip().lower()
        if ov in DOC_TYPE_LABELS:
            return DocTypeGuess(
                doc_type=ov,
                label=DOC_TYPE_LABELS[ov],
                confidence=1.0,
                scores={},
                matched_signals=[],
            )
    return classify(text)


def _render_charts(rid: str, result_dict: dict) -> tuple[dict[str, str], dict[str, Path]]:
    chart_dir = CHART_ROOT / rid
    chart_dir.mkdir(parents=True, exist_ok=True)
    urls: dict[str, str] = {}
    paths: dict[str, Path] = {}
    try:
        p = chart_dir / "category_mix.png"
        render_category_mix(
            category_counts=result_dict["category_counts"], out_path=p,
        )
        urls["category_mix"] = f"/api/charts/{rid}/category_mix.png"
        paths["category_mix"] = p
    except Exception:
        log.exception("category_mix render failed")
    try:
        p = chart_dir / "density.png"
        render_density(
            density_per_100w=result_dict["density"],
            total_hits=len(result_dict["hits"]),
            total_words=result_dict["word_count"],
            out_path=p,
        )
        urls["density"] = f"/api/charts/{rid}/density.png"
        paths["density"] = p
    except Exception:
        log.exception("density render failed")
    return urls, paths


def analyse(
    text: str,
    *,
    doc_type_override: str | None = None,
    skip_ai: bool = False,
    render_charts: bool = True,
    run_id: str | None = None,
) -> AnalysisResult:
    started = time.time()
    rid = run_id or _build_run_id()

    if text is None:
        text = ""
    text = text.strip("﻿")   # nuke any BOM the user pasted

    doc_type = _resolve_doc_type(text, doc_type_override)
    hits = find_terms(text)
    explainer = explain(text, doc_type, hits, skip_ai=skip_ai)
    counts = category_counts(hits)
    density = jargon_density(text, hits)
    word_count = _word_count(text)

    res = AnalysisResult(
        run_id=rid,
        elapsed_ms=int((time.time() - started) * 1000),
        text=text,
        word_count=word_count,
        density=density,
        doc_type=doc_type,
        hits=hits,
        category_counts=counts,
        explainer=explainer,
    )
    if render_charts:
        urls, paths = _render_charts(rid, res.to_dict())
        res.charts = urls
        res.chart_paths = paths

    res.elapsed_ms = int((time.time() - started) * 1000)
    return res
