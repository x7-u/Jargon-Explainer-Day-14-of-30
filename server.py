"""Day 14. Local Flask server for the jargon explainer.

Bound to 127.0.0.1:1014 by default.

Routes:
  GET  /                              renders index.html, sets CSRF cookie
  GET  /api/status                    env + samples + cost log
  GET  /api/samples                   list bundled samples
  GET  /api/samples/<sid>             fetch a sample's text
  GET  /api/glossary                  full deterministic glossary
  POST /api/analyse                   {text, doc_type?, skip_ai?} -> result
  POST /api/export                    write XLSX + CSVs for a cached run
  GET  /api/runs                      cost-log entries
  GET  /api/runs/<id>                 re-open cached run
  GET  /api/charts/<run_id>/<name>    chart PNG
  GET  /api/download/<filename>       download from outputs/
  POST /api/shutdown                  debug only
  GET  /favicon.ico
"""
from __future__ import annotations

import argparse
import logging
import logging.handlers
import os
import re
import secrets
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cost_log import CostLog
from csv_writer import write_hits_csv, write_terms_csv
from doc_type import DOC_TYPE_LABELS
from excel_writer import write_workbook
from flask import Flask, abort, jsonify, make_response, render_template, request, send_file
from glossary import all_terms
from pipeline import analyse
from run_cache import RunCache
from werkzeug.utils import safe_join, secure_filename

from shared.config import DEEPSEEK_API_KEY

HERE = Path(__file__).resolve().parent
SAMPLE_DIR = HERE / "sample_data"
OUTPUTS = HERE / "outputs"
CHART_OUTPUTS = OUTPUTS / "charts"
LOGS = HERE / "logs"

SAMPLES: dict[str, dict] = {
    "bond_prospectus": {
        "label": "Bond prospectus excerpt: 5.250% senior notes, indenture, "
                 "duration, callable, credit default swap.",
    },
    "fund_factsheet": {
        "label": "ETF factsheet: AUM, NAV, expense ratio, tracking error, "
                 "Sharpe, drawdown, beta.",
    },
    "annual_report": {
        "label": "Form 10-K MD&A excerpt: ARR, EBIT margin, debt-to-"
                 "equity, going concern, GAAP, goodwill, impairment.",
    },
    "earnings_call": {
        "label": "Earnings call transcript: ARR, net dollar retention, "
                 "operating leverage, LTV-to-CAC, churn, guidance.",
    },
}

CSRF_COOKIE_NAME = "csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"
MAX_REQUEST_BYTES = 256 * 1024

app = Flask(
    __name__,
    template_folder=str(HERE / "templates"),
    static_folder=str(HERE / "static"),
)
app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES

_analyse_lock = threading.Lock()
_cost_log = CostLog(OUTPUTS / "runs.jsonl")
_run_cache = RunCache(OUTPUTS / "runs")

# ---- Logging ---------------------------------------------------------

LOGS.mkdir(parents=True, exist_ok=True)
_handler = logging.handlers.RotatingFileHandler(
    LOGS / "server.log", maxBytes=512_000, backupCount=3, encoding="utf-8",
)
_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
logging.basicConfig(level=logging.INFO, handlers=[_handler, logging.StreamHandler()])
log = logging.getLogger("day14.server")


def _env_key_ok() -> bool:
    return bool(DEEPSEEK_API_KEY) and not DEEPSEEK_API_KEY.startswith("sk-placeholder")


def _ensure_csrf_cookie(resp):
    if not request.cookies.get(CSRF_COOKIE_NAME):
        resp.set_cookie(
            CSRF_COOKIE_NAME, secrets.token_urlsafe(24),
            samesite="Strict", httponly=False, secure=False, max_age=24 * 3600,
        )
    return resp


def _csrf_check() -> bool:
    cookie = request.cookies.get(CSRF_COOKIE_NAME, "")
    header = request.headers.get(CSRF_HEADER_NAME, "")
    return bool(cookie) and secrets.compare_digest(cookie, header)


def _samples_for_template():
    out = []
    for sid, meta in SAMPLES.items():
        if (SAMPLE_DIR / f"sample_{sid}.txt").exists():
            out.append({"id": sid, "label": meta["label"]})
    return out


def _scrub_error(exc: Exception) -> str:
    raw = f"{type(exc).__name__}: {exc}".replace("\\", "/")
    raw = re.sub(r"sk-[a-zA-Z0-9_\-]{8,}", "sk-[redacted]", raw)
    raw = re.sub(r"[A-Za-z]:/[^\s]+", "[path]", raw)
    return raw[:300]


def _safe_run_id(rid: str) -> bool:
    return bool(rid) and len(rid) <= 64 and rid.replace("-", "").replace("_", "").isalnum()


# ---- Routes ----------------------------------------------------------

@app.route("/")
def index():
    resp = make_response(render_template(
        "index.html",
        env_key_ok=_env_key_ok(),
        samples=_samples_for_template(),
        doc_types=[
            {"id": k, "label": v} for k, v in DOC_TYPE_LABELS.items()
        ],
    ))
    return _ensure_csrf_cookie(resp)


@app.route("/api/status")
def api_status():
    s = _cost_log.summary()
    return jsonify(
        env_key_ok=_env_key_ok(),
        samples=_samples_for_template(),
        glossary_size=len(all_terms()),
        cost_log={
            "runs": s.runs, "cost_usd_total": s.cost_usd_total,
            "last_run_at": s.last_run_at,
            "cost_usd_30d": s.cost_usd_30d, "runs_30d": s.runs_30d,
        },
    )


@app.route("/api/samples")
def api_samples_list():
    return jsonify(samples=_samples_for_template())


@app.route("/api/samples/<sid>")
def api_sample(sid: str):
    sid = (sid or "").strip().lower()
    if sid not in SAMPLES:
        return jsonify(error=f"Unknown sample: {sid}"), 404
    p = SAMPLE_DIR / f"sample_{sid}.txt"
    if not p.is_file():
        return jsonify(error=f"Sample missing: {p.name}"), 404
    return jsonify(text=p.read_text(encoding="utf-8"), id=sid)


@app.route("/api/glossary")
def api_glossary():
    return jsonify(
        terms=[t.to_dict() for t in all_terms()],
        size=len(all_terms()),
    )


@app.route("/api/analyse", methods=["POST"])
def api_analyse():
    if not _csrf_check():
        return jsonify(error="CSRF token missing or invalid."), 403
    if not _analyse_lock.acquire(blocking=False):
        return jsonify(error="Another analysis is already running."), 429
    try:
        if not request.is_json:
            return jsonify(error="Send JSON: {text, doc_type?, skip_ai?}."), 400
        body = request.get_json(silent=True) or {}
        text = str(body.get("text") or "").strip()
        if not text:
            return jsonify(error="No text provided."), 400
        if len(text) > 100_000:
            return jsonify(error="Text exceeds 100,000 chars cap."), 413
        doc_type_override = (body.get("doc_type") or "").strip().lower() or None
        skip_ai = bool(body.get("skip_ai") or False)

        try:
            result = analyse(
                text, doc_type_override=doc_type_override, skip_ai=skip_ai,
            )
        except Exception as e:
            log.exception("analyse failed")
            return jsonify(error=f"Internal error: {_scrub_error(e)}"), 500

        payload = result.to_dict()
        try:
            _run_cache.save(result.run_id, payload)
        except Exception:
            log.exception("run cache save failed")

        try:
            _cost_log.append(
                doc_type=result.doc_type.doc_type,
                doc_type_confidence=result.doc_type.confidence,
                hits=len(result.hits),
                density=result.density,
                cost_usd=float(result.explainer.to_dict().get("cost_usd", 0) or 0),
                model=result.explainer.to_dict().get("model", ""),
                elapsed_ms=result.elapsed_ms,
                skipped_ai=skip_ai,
            )
        except Exception:
            log.exception("cost log append failed")

        return jsonify(payload)
    finally:
        try:
            _analyse_lock.release()
        except RuntimeError:
            pass


@app.route("/api/export", methods=["POST"])
def api_export():
    if not _csrf_check():
        return jsonify(error="CSRF token missing or invalid."), 403
    rid = (request.form.get("run_id") or "").strip()
    if not _safe_run_id(rid):
        return jsonify(error="Invalid run id."), 400
    payload = _run_cache.get(rid)
    if payload is None:
        return jsonify(error="Run not cached."), 404
    chart_paths = {}
    for name in ("category_mix", "density"):
        p = CHART_OUTPUTS / rid / f"{name}.png"
        if p.is_file():
            chart_paths[name] = p
    try:
        xlsx = write_workbook(payload, OUTPUTS, chart_paths=chart_paths)
        terms_csv = write_terms_csv(payload, OUTPUTS)
        hits_csv = write_hits_csv(payload, OUTPUTS)
    except Exception as e:
        log.exception("export failed")
        return jsonify(error=f"Export failed: {_scrub_error(e)}"), 500
    return jsonify(
        xlsx=xlsx.name,
        terms_csv=terms_csv.name,
        hits_csv=hits_csv.name,
    )


@app.route("/api/runs")
def api_runs_list():
    entries = _cost_log.entries(limit=200)
    out = []
    for e in entries:
        eid = e.get("id")
        cached = bool(eid) and (_run_cache.root / f"{eid}.json").is_file()
        out.append({**e, "cached": cached})
    return jsonify(entries=out)


@app.route("/api/runs/<run_id>")
def api_run_get(run_id: str):
    if not _safe_run_id(run_id):
        return jsonify(error="Invalid run id."), 400
    payload = _run_cache.get(run_id)
    if payload is None:
        return jsonify(error="Run not cached."), 404
    return jsonify(payload)


@app.route("/api/charts/<run_id>/<name>")
def api_chart(run_id: str, name: str):
    if not _safe_run_id(run_id):
        abort(400)
    if name not in {"category_mix.png", "density.png"}:
        abort(400)
    safe = safe_join(str(CHART_OUTPUTS), run_id, name)
    if not safe or not Path(safe).is_file():
        abort(404)
    return send_file(safe, mimetype="image/png")


@app.route("/api/download/<filename>")
def api_download(filename: str):
    safe = safe_join(str(OUTPUTS), secure_filename(filename))
    if not safe or not Path(safe).is_file():
        abort(404)
    return send_file(safe, as_attachment=True)


@app.errorhandler(413)
def too_large(_e):
    return jsonify(
        error=f"Request exceeds {MAX_REQUEST_BYTES // 1024} KB cap."
    ), 413


@app.route("/api/shutdown", methods=["POST"])
def api_shutdown():
    if not (app.debug or os.getenv("DAY14_ALLOW_SHUTDOWN") == "1"):
        return jsonify(error="Shutdown is disabled."), 403
    func = request.environ.get("werkzeug.server.shutdown")
    if func is None:
        os._exit(0)
    func()
    return jsonify(stopped=True)


@app.route("/favicon.ico")
def favicon():
    p = HERE / "static" / "favicon.svg"
    if p.is_file():
        return send_file(p)
    return ("", 204)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=int(os.getenv("DAY14_PORT", "1014")))
    p.add_argument("--debug", action="store_true")
    args = p.parse_args(argv)
    log.info("Day 14 Jargon Explainer starting on http://%s:%s", args.host, args.port)
    app.run(host=args.host, port=args.port, debug=args.debug, use_reloader=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
