"""Day 14. Excel writer for the jargon explainer.

Five sheets:
  1. Summary       title + doc-type + density + chart embeds
  2. Glossary      one row per matched term: code, term, category,
                   occurrences, plain English, worked example
  3. Hits          one row per occurrence: code, term, surface, span,
                   snippet
  4. Rewrites      original-vs-plain side-by-side rewrites from the AI
  5. New Jargon    AI-discovered terms not in the deterministic glossary
"""
from __future__ import annotations

import datetime as dt
import logging
import re
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

log = logging.getLogger(__name__)

INK_HEX = "1A1A1A"

CATEGORY_FILLS = {
    "bonds":             "FBE7A1",
    "equities":          "C5E2DD",
    "derivatives":       "F8D2C5",
    "ratios":            "C6CCEB",
    "accounting":        "D8EFC4",
    "macro":             "DEC8F2",
    "valuation":         "F8D2D2",
    "corporate_finance": "B7CAE2",
    "risk":              "F1C5C5",
    "funds":             "F8D6A6",
    "credit":            "D8C0B6",
    "regulatory":        "B6C2C7",
    "saas":              "F8C7DD",
}


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (s or "untitled").lower()).strip("_")[:40]


def _ts() -> str:
    return dt.datetime.now().strftime("%Y%m%d-%H%M")


def _set_col_widths(ws, widths: list[tuple[int, float]]):
    for col, w in widths:
        ws.column_dimensions[get_column_letter(col)].width = w


def _header_row(ws, row: int, labels: list[str]):
    for i, lab in enumerate(labels, start=1):
        c = ws.cell(row=row, column=i, value=lab)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=INK_HEX)
        c.alignment = Alignment(horizontal="left", vertical="center")


def _sheet_summary(wb, result: dict, chart_paths: dict[str, Path] | None):
    ws = wb.create_sheet("Summary")
    doc_type = result.get("doc_type", {}) or {}
    explainer = result.get("explainer", {}) or {}
    hits = result.get("hits", []) or []
    density = result.get("density")

    ws["A1"] = "Financial Jargon Explainer"
    ws["A1"].font = Font(bold=True, size=18, color=INK_HEX)
    ws["A2"] = f"Generated {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}"
    ws["A2"].font = Font(italic=True, color="6E6E6E")

    rows = [
        ("Document type",     doc_type.get("label") or "Generic financial text"),
        ("Confidence",        f"{(doc_type.get('confidence') or 0) * 100:.0f}%"),
        ("Distinct terms",    len(explainer.get("explanations", []))),
        ("Total occurrences", len(hits)),
        ("Words in source",   result.get("word_count")),
        ("Density",           f"{density:.1f} per 100 words" if density is not None else "n/a"),
        ("AI source",         explainer.get("source", "fallback")),
        ("AI cost (USD)",     f"{explainer.get('cost_usd', 0):.6f}"),
    ]
    for i, (k, v) in enumerate(rows, start=4):
        ws.cell(row=i, column=1, value=k).font = Font(bold=True)
        ws.cell(row=i, column=2, value=v)

    # Plain-English summary from the AI
    ws["A14"] = "Plain-English summary"
    ws["A14"].font = Font(bold=True, size=12)
    ws["A15"] = explainer.get("summary", "")
    ws["A15"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[15].height = 60

    # Embed chart PNGs
    if chart_paths:
        anchor_row = 18
        for name, p in chart_paths.items():
            if p and Path(p).is_file():
                try:
                    with open(p, "rb") as f:
                        img_bytes = BytesIO(f.read())
                    img = XLImage(img_bytes)
                    img.width = 540
                    img.height = 220
                    ws.add_image(img, f"A{anchor_row}")
                    anchor_row += 13
                except Exception:
                    log.exception("could not embed %s", name)

    _set_col_widths(ws, [(1, 22), (2, 90)])


def _sheet_glossary(wb, result: dict):
    ws = wb.create_sheet("Glossary")
    explanations = (result.get("explainer") or {}).get("explanations", [])
    hits = result.get("hits", []) or []
    occ: dict[str, int] = {}
    for h in hits:
        occ[h["code"]] = occ.get(h["code"], 0) + 1

    _header_row(ws, 1, [
        "Code", "Term", "Category", "Occurrences",
        "Plain English", "Worked example",
    ])
    for i, ex in enumerate(explanations, start=2):
        ws.cell(row=i, column=1, value=ex.get("code"))
        ws.cell(row=i, column=2, value=ex.get("term")).font = Font(bold=True)
        cat_cell = ws.cell(row=i, column=3, value=ex.get("category"))
        cat = (ex.get("category") or "").lower()
        if cat in CATEGORY_FILLS:
            cat_cell.fill = PatternFill("solid", fgColor=CATEGORY_FILLS[cat])
        ws.cell(row=i, column=4, value=occ.get(ex.get("code"), 0))
        ws.cell(row=i, column=5, value=ex.get("plain_english")).alignment = (
            Alignment(wrap_text=True, vertical="top")
        )
        ws.cell(row=i, column=6, value=ex.get("worked_example")).alignment = (
            Alignment(wrap_text=True, vertical="top")
        )
        ws.row_dimensions[i].height = 60

    if explanations:
        ws.auto_filter.ref = f"A1:F{1 + len(explanations)}"
    _set_col_widths(ws, [(1, 14), (2, 22), (3, 18), (4, 10),
                         (5, 60), (6, 60)])


def _sheet_hits(wb, result: dict):
    ws = wb.create_sheet("Hits")
    hits = result.get("hits", []) or []

    _header_row(ws, 1, [
        "Code", "Term", "Surface", "Category", "Start", "End", "Snippet",
    ])
    for i, h in enumerate(hits, start=2):
        ws.cell(row=i, column=1, value=h.get("code"))
        ws.cell(row=i, column=2, value=h.get("term"))
        ws.cell(row=i, column=3, value=h.get("surface")).font = Font(bold=True)
        ws.cell(row=i, column=4, value=h.get("category"))
        ws.cell(row=i, column=5, value=h.get("start"))
        ws.cell(row=i, column=6, value=h.get("end"))
        ctx_b = (h.get("context_before") or "").replace("\n", " ").strip()
        ctx_a = (h.get("context_after") or "").replace("\n", " ").strip()
        snippet = ctx_b + " [" + (h.get("surface") or "") + "] " + ctx_a
        c = ws.cell(row=i, column=7, value=snippet[:500])
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[i].height = 36

    if hits:
        ws.auto_filter.ref = f"A1:G{1 + len(hits)}"
    _set_col_widths(ws, [(1, 14), (2, 22), (3, 16), (4, 16),
                         (5, 8), (6, 8), (7, 80)])


def _sheet_rewrites(wb, result: dict):
    ws = wb.create_sheet("Rewrites")
    rewrites = (result.get("explainer") or {}).get("plain_english_rewrites", [])

    _header_row(ws, 1, ["Original sentence", "Plain English"])
    for i, r in enumerate(rewrites, start=2):
        c1 = ws.cell(row=i, column=1, value=r.get("original"))
        c1.alignment = Alignment(wrap_text=True, vertical="top")
        c2 = ws.cell(row=i, column=2, value=r.get("plain"))
        c2.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[i].height = 60

    _set_col_widths(ws, [(1, 70), (2, 70)])


def _sheet_new_jargon(wb, result: dict):
    ws = wb.create_sheet("New Jargon")
    new = (result.get("explainer") or {}).get("new_jargon", [])

    _header_row(ws, 1, ["Term suggested for the glossary"])
    for i, t in enumerate(new, start=2):
        ws.cell(row=i, column=1, value=t)
    if not new:
        ws["A2"] = "(none)"
        ws["A2"].font = Font(italic=True, color="6E6E6E")
    _set_col_widths(ws, [(1, 40)])


def write_workbook(
    result: dict, out_dir: Path,
    *, chart_paths: dict[str, Path] | None = None,
) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    wb.remove(wb.active)

    _sheet_summary(wb, result, chart_paths)
    _sheet_glossary(wb, result)
    _sheet_hits(wb, result)
    _sheet_rewrites(wb, result)
    _sheet_new_jargon(wb, result)

    rid = result.get("run_id", "norun")
    doc_type = ((result.get("doc_type") or {}).get("doc_type") or "generic")
    out_path = out_dir / f"jargon_{_slug(doc_type)}_{rid}_{_ts()}.xlsx"
    wb.save(out_path)
    return out_path
