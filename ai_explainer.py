"""Day 14. AI explainer.

Given the user's text, the document type, and the matched glossary
hits, ask DeepSeek V4 to:

  1. Pick the right reading of each term in this document type.
     (e.g. 'duration' in a bond prospectus means rate-sensitivity in
     years; in a project plan it just means how long something takes.)
  2. Generate a worked example using actual figures from the user's
     text where they appear (e.g. 'in your factsheet, AUM = USD 5bn').
  3. Re-write up to 3 confusing sentences from the source text in
     plain English.
  4. Surface up to 5 jargon terms that DON'T appear in our glossary
     but should (so we can grow the glossary over time).

Cost target: ~$0.0005 per call. JSON mode, max 1500 output tokens.

The fallback writer (used when skip_ai or the API call fails) uses
the deterministic glossary entries verbatim and skips the
plain-English rewrite + new-jargon discovery.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from doc_type import DOC_TYPE_LABELS, DocTypeGuess
from glossary import GlossaryEntry
from jargon_finder import JargonHit, matched_entries

from shared.deepseek_client import CallResult, ask_deepseek_json_with_stats

log = logging.getLogger(__name__)


_SYSTEM = (
    "You are a financial-literacy editor whose job is to take a "
    "paragraph of dense financial text and produce a glossary that "
    "explains each piece of jargon in plain English, tuned to the "
    "specific document type the user is reading.\n\n"

    "Return a single JSON object with this schema:\n"
    "{\n"
    "  \"explanations\": list, one entry per glossary term we provide. "
    "Each entry: {\"code\": str, \"plain_english\": str, "
    "\"worked_example\": str}. Keep plain_english under 60 words. "
    "Worked example uses figures from the source text if relevant "
    "ones appear; otherwise an illustrative example.\n"
    "  \"plain_english_rewrites\": list of up to 3 entries. Each: "
    "{\"original\": str (the original sentence), \"plain\": str "
    "(your rewrite, under 30 words)}. Pick the 3 most jargon-heavy "
    "or hardest-to-parse sentences in the source text.\n"
    "  \"new_jargon\": list of up to 5 short strings, each one a "
    "finance term that appeared in the source text but is NOT in our "
    "glossary. Lowercase, canonical form.\n"
    "  \"summary\": one sentence summarising what the document is "
    "about, in plain English.\n"
    "}\n\n"

    "Rules:\n"
    "- Use plain English, no jargon-explaining-jargon.\n"
    "- Stay specific to the document type the user provides.\n"
    "- Do NOT invent figures; only cite numbers that appear in the "
    "source text.\n"
    "- Do NOT recommend buying or selling specific securities.\n"
    "- Keep each list item under the length cap stated above."
)


@dataclass
class TermExplanation:
    code: str
    term: str
    category: str
    plain_english: str
    worked_example: str
    source: str = "deepseek"

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "term": self.term,
            "category": self.category,
            "plain_english": self.plain_english,
            "worked_example": self.worked_example,
            "source": self.source,
        }


@dataclass
class ExplainerResult:
    explanations: list[TermExplanation]
    plain_english_rewrites: list[dict]
    new_jargon: list[str]
    summary: str
    call: CallResult | None = None
    source: str = "deepseek"

    def to_dict(self) -> dict:
        return {
            "explanations": [e.to_dict() for e in self.explanations],
            "plain_english_rewrites": list(self.plain_english_rewrites),
            "new_jargon": list(self.new_jargon),
            "summary": self.summary,
            "source": self.source,
            "cost_usd": (self.call.cost_usd if self.call else 0.0),
            "model": (self.call.model if self.call else "deterministic"),
            "latency_ms": (self.call.latency_ms if self.call else 0),
            "input_tokens": (self.call.input_tokens if self.call else 0),
            "output_tokens": (self.call.output_tokens if self.call else 0),
        }


# ----------------------------------------------------------------------
# Fallback writer (no AI; uses the glossary verbatim)
# ----------------------------------------------------------------------

def fallback_explain(
    text: str, doc_type: DocTypeGuess, hits: list[JargonHit],
) -> ExplainerResult:
    entries = matched_entries(hits)
    explanations = [
        TermExplanation(
            code=e.code,
            term=e.term,
            category=e.category,
            plain_english=e.definition,
            worked_example=e.worked_example,
            source="fallback",
        )
        for e in entries
    ]
    summary = (
        f"This text reads as a {DOC_TYPE_LABELS.get(doc_type.doc_type, 'financial document')}. "
        f"It contains {len(entries)} distinct finance terms covered by the glossary."
        if entries else
        "This text contains no finance terms our deterministic glossary recognises."
    )
    return ExplainerResult(
        explanations=explanations,
        plain_english_rewrites=[],
        new_jargon=[],
        summary=summary,
        source="fallback",
    )


# ----------------------------------------------------------------------
# Live caller
# ----------------------------------------------------------------------

def _build_prompt(
    text: str, doc_type: DocTypeGuess, entries: list[GlossaryEntry],
    hits: list[JargonHit],
) -> str:
    lines: list[str] = []
    lines.append(f"Document type the user provided: {doc_type.label}")
    lines.append(
        f"Confidence: {doc_type.confidence:.2f} (closer to 1.0 means more confident)."
    )
    lines.append("")
    lines.append("Source text (verbatim, between the rules below):")
    lines.append("--- BEGIN SOURCE ---")
    lines.append(text)
    lines.append("--- END SOURCE ---")
    lines.append("")
    lines.append(
        f"Glossary terms our deterministic finder matched in the text "
        f"({len(entries)} distinct codes; {len(hits)} total occurrences):"
    )
    lines.append("")
    for e in entries:
        # Surface forms actually seen in the user's text for this code
        seen_surfaces = sorted({h.surface for h in hits if h.code == e.code})
        seen_str = ", ".join(seen_surfaces[:5])
        lines.append(f"- code: {e.code}")
        lines.append(f"  term: {e.term}")
        lines.append(f"  category: {e.category}")
        lines.append(f"  surfaces seen: {seen_str}")
        lines.append(f"  glossary baseline: {e.definition}")
        if e.disambiguation:
            lines.append(f"  disambiguation hint: {e.disambiguation}")
        lines.append("")
    lines.append(
        "Now produce the JSON object as specified. Tailor each "
        "plain_english explanation to how the term is used in THIS "
        "document type. Use figures from the source text where they "
        "naturally fit; otherwise pick small round numbers."
    )
    return "\n".join(lines)


def fetch_explanations(
    text: str,
    doc_type: DocTypeGuess,
    hits: list[JargonHit],
    *,
    max_tokens: int = 1500,
) -> ExplainerResult:
    """Call DeepSeek with the digest. Raises on API failure (the caller
    handles fallback)."""
    entries = matched_entries(hits)
    if not entries:
        # Nothing to ask the AI about; return a structured empty result.
        return ExplainerResult(
            explanations=[],
            plain_english_rewrites=[],
            new_jargon=[],
            summary="No finance terms in our glossary matched this text.",
            source="fallback",
        )

    prompt = _build_prompt(text, doc_type, entries, hits)
    parsed, call = ask_deepseek_json_with_stats(
        prompt, system=_SYSTEM, max_tokens=max_tokens,
    )

    raw_explanations = parsed.get("explanations") or []
    by_code_explanation: dict[str, dict] = {}
    for x in raw_explanations:
        code = str(x.get("code", "")).strip().lower()
        if code:
            by_code_explanation[code] = x

    out_explanations: list[TermExplanation] = []
    for e in entries:
        x = by_code_explanation.get(e.code, {})
        plain = str(x.get("plain_english", "")).strip() or e.definition
        example = str(x.get("worked_example", "")).strip() or e.worked_example
        out_explanations.append(TermExplanation(
            code=e.code, term=e.term, category=e.category,
            plain_english=plain, worked_example=example,
            source="deepseek",
        ))

    rewrites_raw = parsed.get("plain_english_rewrites") or []
    rewrites: list[dict] = []
    for r in rewrites_raw[:3]:
        original = str(r.get("original", "")).strip()
        plain = str(r.get("plain", "")).strip()
        if original and plain:
            rewrites.append({"original": original, "plain": plain})

    new_jargon = [
        str(t).strip().lower()
        for t in (parsed.get("new_jargon") or [])
        if str(t).strip()
    ][:5]
    summary = str(parsed.get("summary", "")).strip() or (
        f"This text reads as a {doc_type.label}."
    )

    return ExplainerResult(
        explanations=out_explanations,
        plain_english_rewrites=rewrites,
        new_jargon=new_jargon,
        summary=summary,
        call=call,
    )


def explain(
    text: str, doc_type: DocTypeGuess, hits: list[JargonHit],
    *, skip_ai: bool = False,
) -> ExplainerResult:
    """Top-level convenience: skip-AI -> fallback, else try DeepSeek and
    fall back on failure."""
    if skip_ai or not hits:
        return fallback_explain(text, doc_type, hits) if hits else ExplainerResult(
            explanations=[],
            plain_english_rewrites=[],
            new_jargon=[],
            summary="No finance terms in our glossary matched this text.",
            source="fallback",
        )
    try:
        return fetch_explanations(text, doc_type, hits)
    except Exception:
        log.exception("AI explainer failed; using deterministic fallback")
        return fallback_explain(text, doc_type, hits)
