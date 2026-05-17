"""Day 14. CLI for the jargon explainer.

Usage:
  python day-14-jargon-explainer/main.py --sample bond_prospectus --skip-ai
  python day-14-jargon-explainer/main.py --text "Yield on the 10-year is 4.5%..." --skip-ai
  python day-14-jargon-explainer/main.py --file path/to/text.txt
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from csv_writer import write_hits_csv, write_terms_csv
from excel_writer import write_workbook
from pipeline import analyse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("day14.main")

HERE = Path(__file__).resolve().parent
SAMPLE_DIR = HERE / "sample_data"
OUTPUTS = HERE / "outputs"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Day 14 Jargon Explainer CLI.")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--sample", help="bundled sample id (bond_prospectus / fund_factsheet / annual_report / earnings_call)")
    src.add_argument("--text",   help="literal text on the command line")
    src.add_argument("--file",   help="path to a .txt file")
    p.add_argument("--doc-type", help="override the auto-detected doc type")
    p.add_argument("--skip-ai", action="store_true",
                   help="use deterministic fallback (no DeepSeek call)")
    p.add_argument("--no-charts", action="store_true",
                   help="skip chart rendering")
    p.add_argument("--export", action="store_true",
                   help="write workbook + 2 CSVs to outputs/")
    p.add_argument("--json-out", help="dump to_dict() to this path as JSON")
    args = p.parse_args(argv)

    if args.sample:
        sf = SAMPLE_DIR / f"sample_{args.sample}.txt"
        if not sf.is_file():
            p.error(f"sample not found: {sf.name}")
        text = sf.read_text(encoding="utf-8")
    elif args.text:
        text = args.text
    else:
        f = Path(args.file)
        if not f.is_file():
            p.error(f"file not found: {f}")
        text = f.read_text(encoding="utf-8")

    res = analyse(
        text, doc_type_override=args.doc_type,
        skip_ai=args.skip_ai, render_charts=not args.no_charts,
    )
    d = res.to_dict()

    print()
    print(f"  Run id:        {d['run_id']}")
    print(f"  Doc type:      {d['doc_type']['label']}  (confidence {d['doc_type']['confidence'] * 100:.0f}%)")
    print(f"  Words:         {d['word_count']:>5}")
    print(f"  Distinct terms:{len(d['explainer']['explanations']):>5}")
    print(f"  Total hits:    {len(d['hits']):>5}")
    if d['density'] is not None:
        print(f"  Density:       {d['density']:>5.1f} hits per 100 words")
    print(f"  AI source:     {d['explainer'].get('source', 'fallback')}")
    print()
    print("  Top 5 matched terms:")
    for ex in d['explainer']['explanations'][:5]:
        print(f"    - [{ex['category']:>17}]  {ex['term']}: {ex['plain_english'][:80]}")

    if args.export:
        xlsx = write_workbook(d, OUTPUTS, chart_paths=res.chart_paths)
        terms_csv = write_terms_csv(d, OUTPUTS)
        hits_csv = write_hits_csv(d, OUTPUTS)
        print(f"  Wrote: {xlsx.name}")
        print(f"         {terms_csv.name}")
        print(f"         {hits_csv.name}")

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(d, indent=2, default=str), encoding="utf-8",
        )
        print(f"  Wrote: {args.json_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
