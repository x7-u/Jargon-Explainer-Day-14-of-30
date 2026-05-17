"""Day 14. CSV writers for the jargon explainer.

Two CSVs per run, all utf-8-sig:
  - terms.csv     one row per matched term: code, term, category,
                  occurrences, plain_english, worked_example
  - hits.csv      one row per hit (including duplicates): code, term,
                  surface, category, start, end, snippet
"""
from __future__ import annotations

import csv
from pathlib import Path


def _safe_str(v) -> str:
    if v is None:
        return ""
    s = str(v)
    if s[:1] in ("=", "+", "-", "@"):
        return "'" + s
    return s


def write_terms_csv(result_dict: dict, out_dir: Path) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rid = result_dict.get("run_id", "norun")
    out_path = out_dir / f"jargon_terms_{rid}.csv"

    cols = [
        "code", "term", "category", "occurrences",
        "plain_english", "worked_example",
    ]

    # Build the per-code aggregate from explanations + hits
    explanations = {
        e["code"]: e for e in (result_dict.get("explainer", {}) or {}).get("explanations", [])
    }
    hits = result_dict.get("hits", []) or []
    occ: dict[str, int] = {}
    for h in hits:
        occ[h["code"]] = occ.get(h["code"], 0) + 1

    # Use the order of explanations (== order of first-occurrence in text)
    with out_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for code, ex in explanations.items():
            row = [
                _safe_str(code),
                _safe_str(ex.get("term")),
                _safe_str(ex.get("category")),
                _safe_str(occ.get(code, 0)),
                _safe_str(ex.get("plain_english")),
                _safe_str(ex.get("worked_example")),
            ]
            w.writerow(row)
    return out_path


def write_hits_csv(result_dict: dict, out_dir: Path) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rid = result_dict.get("run_id", "norun")
    out_path = out_dir / f"jargon_hits_{rid}.csv"

    cols = ["code", "term", "surface", "category", "start", "end", "snippet"]
    hits = result_dict.get("hits", []) or []

    with out_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for h in hits:
            ctx_b = (h.get("context_before") or "").replace("\n", " ").strip()
            ctx_a = (h.get("context_after") or "").replace("\n", " ").strip()
            snippet = (ctx_b + " [" + (h.get("surface") or "") + "] " + ctx_a).strip()
            w.writerow([
                _safe_str(h.get("code")),
                _safe_str(h.get("term")),
                _safe_str(h.get("surface")),
                _safe_str(h.get("category")),
                _safe_str(h.get("start")),
                _safe_str(h.get("end")),
                _safe_str(snippet[:300]),
            ])
    return out_path
