"""Day 14. Document-type classifier.

Heuristic-only (no AI in this layer). Looks at keyword density to
predict the document type so the AI explainer can tune its prose for
the right audience.

Returns one of:
  bond_prospectus
  fund_factsheet
  annual_report
  earnings_call
  research_note
  generic        (fallback when no signal is strong enough)
"""
from __future__ import annotations

import re
from dataclasses import dataclass

DocType = str   # see DOC_TYPES tuple below

DOC_TYPES = (
    "bond_prospectus",
    "fund_factsheet",
    "annual_report",
    "earnings_call",
    "research_note",
    "generic",
)

DOC_TYPE_LABELS = {
    "bond_prospectus": "Bond prospectus",
    "fund_factsheet":  "Fund factsheet",
    "annual_report":   "Annual report",
    "earnings_call":   "Earnings call transcript",
    "research_note":   "Research note",
    "generic":         "Generic financial text",
}

# Each rule is a list of (regex, weight) pairs. Higher total = better fit.
_RULES: dict[str, list[tuple[str, int]]] = {
    "bond_prospectus": [
        (r"\bcoupon\b",          3),
        (r"\bmaturit(y|ies)\b",  3),
        (r"\bissuer\b",          3),
        (r"\bindenture\b",       4),
        (r"\bcovenant\b",        3),
        (r"\bredemption\b",      2),
        (r"\bcallable\b",        2),
        (r"\btrustee\b",         2),
        (r"\bbond\b",            2),
        (r"\bdebenture\b",       3),
    ],
    "fund_factsheet": [
        (r"\bfactsheet\b",                    5),
        (r"\bAUM\b",                          3),
        (r"\bNAV\b",                          3),
        (r"\bbenchmark\b",                    2),
        (r"\bexpense ratio\b",                3),
        (r"\bongoing charge\w*\b",            3),
        (r"\btracking error\b",               3),
        (r"\bmorningstar rating\b",           3),
        (r"\bmanagement fee\b",               2),
    ],
    "annual_report": [
        (r"\b10-?K\b",                        4),
        (r"\bManagement('|’)s?\s+Discussion\s+and\s+Analysis\b", 5),
        (r"\bMD&A\b",                         4),
        (r"\bRisk Factors\b",                 4),
        (r"\bgoing concern\b",                3),
        (r"\bauditor\b",                      2),
        (r"\bfiscal year\b",                  2),
        (r"\bForm\s+10-K\b",                  4),
        (r"\bannual report\b",                3),
    ],
    "earnings_call": [
        (r"\bearnings call\b",                4),
        (r"\bguidance\b",                     2),
        (r"\bguid(ed|ing)\b",                 1),
        (r"\boperator\b",                     2),
        (r"\b(?:Q\d|fiscal\s+Q\d)\b",         2),
        (r"\bnext quarter\b",                 2),
        (r"\b\bCEO\b|\bCFO\b",                1),
        (r"\bAnalyst\b",                      1),
        (r"\bcompar(?:able|ed?) to last (?:year|quarter)\b", 2),
    ],
    "research_note": [
        (r"\bprice target\b",                 3),
        (r"\b(?:buy|sell|hold)\b\s+(?:rating|recommendation)\b", 3),
        (r"\boutperform\b",                   2),
        (r"\bunderperform\b",                 2),
        (r"\binitiat(?:e|ing) coverage\b",    4),
        (r"\bovervalued\b|\bundervalued\b",   2),
        (r"\bSee important disclosures\b",    3),
    ],
}

# Compile patterns once.
_COMPILED: dict[str, list[tuple[re.Pattern, int]]] = {
    dt: [(re.compile(rx, re.IGNORECASE), w) for rx, w in rules]
    for dt, rules in _RULES.items()
}


@dataclass
class DocTypeGuess:
    doc_type: DocType
    label: str
    confidence: float            # 0..1
    scores: dict[str, int]       # raw scores per type
    matched_signals: list[str]   # patterns that fired (for the top type)

    def to_dict(self) -> dict:
        return {
            "doc_type": self.doc_type,
            "label": self.label,
            "confidence": self.confidence,
            "scores": dict(self.scores),
            "matched_signals": list(self.matched_signals),
        }


def classify(text: str) -> DocTypeGuess:
    if not text or not text.strip():
        return DocTypeGuess(
            doc_type="generic",
            label=DOC_TYPE_LABELS["generic"],
            confidence=0.0,
            scores={},
            matched_signals=[],
        )

    scores: dict[str, int] = {}
    matched: dict[str, list[str]] = {}
    for dt, rules in _COMPILED.items():
        s = 0
        sig: list[str] = []
        for rx, w in rules:
            n = len(rx.findall(text))
            if n:
                s += n * w
                sig.append(rx.pattern)
        scores[dt] = s
        matched[dt] = sig

    if not any(scores.values()):
        return DocTypeGuess(
            doc_type="generic",
            label=DOC_TYPE_LABELS["generic"],
            confidence=0.0,
            scores=scores,
            matched_signals=[],
        )

    top_dt = max(scores, key=lambda k: scores[k])
    top_score = scores[top_dt]
    other_total = sum(v for k, v in scores.items() if k != top_dt)
    # Confidence = top / (top + others), clamped to [0, 1]
    conf = top_score / (top_score + other_total) if (top_score + other_total) else 0.0

    # If the winning score is small in absolute terms, fall back to generic.
    if top_score < 4:
        return DocTypeGuess(
            doc_type="generic",
            label=DOC_TYPE_LABELS["generic"],
            confidence=conf,
            scores=scores,
            matched_signals=matched[top_dt],
        )

    return DocTypeGuess(
        doc_type=top_dt,
        label=DOC_TYPE_LABELS[top_dt],
        confidence=conf,
        scores=scores,
        matched_signals=matched[top_dt],
    )
