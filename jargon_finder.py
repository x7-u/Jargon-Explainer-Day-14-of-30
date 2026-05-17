"""Day 14. Jargon finder.

Scans pasted text for terms that appear in the glossary, returns each
match with:

  - The matched surface form (as it appeared in the text)
  - The canonical glossary code
  - Character span (start, end) in the original text
  - A windowed context snippet (~140 chars on each side)

Matching rules:
  - Whole-word, case-insensitive
  - Multi-word forms are matched in their entirety, longest-first
    ('yield to maturity' wins over 'yield' when both could match)
  - Punctuation around the surface form does not block a match
  - Each text span is matched at most once (no overlapping matches)
  - One canonical code can hit multiple times across the text; we return
    every span, but the UI may choose to highlight just the first
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from glossary import GlossaryEntry, all_surface_forms, by_code

CONTEXT_WINDOW = 140


@dataclass
class JargonHit:
    code: str                # glossary code (e.g. "duration")
    term: str                # canonical display label (e.g. "duration")
    surface: str             # exact text matched (e.g. "Duration")
    category: str
    start: int               # character offset in the source text
    end: int
    context_before: str
    context_after: str

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "term": self.term,
            "surface": self.surface,
            "category": self.category,
            "start": self.start,
            "end": self.end,
            "context_before": self.context_before,
            "context_after": self.context_after,
        }


def _build_pattern() -> re.Pattern:
    """Build one big regex that matches any glossary surface form on a
    word boundary, longest-first to bias multi-word forms."""
    forms = [re.escape(f) for f, _ in all_surface_forms()]
    if not forms:
        # Empty glossary; build a never-matching pattern.
        return re.compile(r"^(?!.*)$")
    # \b would not handle an alias ending in a hyphen or non-word
    # character (e.g. "P/E" has a / in it). Use lookbehind/lookahead
    # for a non-letter / non-digit character or string boundary.
    body = "|".join(forms)
    return re.compile(
        rf"(?<![A-Za-z0-9])(?:{body})(?![A-Za-z0-9])",
        flags=re.IGNORECASE,
    )


_PATTERN = _build_pattern()
_FORM_TO_CODE: dict[str, str] = {f.lower(): c for f, c in all_surface_forms()}


def find_terms(
    text: str, *,
    max_hits: int = 500,
    context_window: int = CONTEXT_WINDOW,
) -> list[JargonHit]:
    """Return a list of JargonHit, in source-order, deduplicated by span."""
    if not text:
        return []
    out: list[JargonHit] = []
    seen_spans: set[tuple[int, int]] = set()

    for m in _PATTERN.finditer(text):
        if (m.start(), m.end()) in seen_spans:
            continue
        seen_spans.add((m.start(), m.end()))

        surface = m.group(0)
        code = _FORM_TO_CODE.get(surface.lower())
        if code is None:
            continue
        entry = by_code(code)
        if entry is None:
            continue

        before_start = max(0, m.start() - context_window)
        after_end = min(len(text), m.end() + context_window)
        context_before = text[before_start:m.start()]
        context_after = text[m.end():after_end]

        out.append(JargonHit(
            code=code,
            term=entry.term,
            surface=surface,
            category=entry.category,
            start=m.start(),
            end=m.end(),
            context_before=context_before,
            context_after=context_after,
        ))
        if len(out) >= max_hits:
            break

    return out


def unique_codes(hits: list[JargonHit]) -> list[str]:
    """Return distinct glossary codes in first-occurrence order."""
    seen: set[str] = set()
    out: list[str] = []
    for h in hits:
        if h.code in seen:
            continue
        seen.add(h.code)
        out.append(h.code)
    return out


def category_counts(hits: list[JargonHit]) -> dict[str, int]:
    """Return {category: count of hits} (counts every hit, not unique terms)."""
    out: dict[str, int] = {}
    for h in hits:
        out[h.category] = out.get(h.category, 0) + 1
    return out


def jargon_density(text: str, hits: list[JargonHit]) -> float | None:
    """Hits per 100 words. Returns None for empty text."""
    if not text or not text.strip():
        return None
    word_count = len(re.findall(r"\b[\w']+\b", text))
    if word_count == 0:
        return None
    return len(hits) / word_count * 100


def matched_entries(hits: list[JargonHit]) -> list[GlossaryEntry]:
    """Return distinct glossary entries in first-hit order."""
    out: list[GlossaryEntry] = []
    seen: set[str] = set()
    for h in hits:
        if h.code in seen:
            continue
        seen.add(h.code)
        e = by_code(h.code)
        if e is not None:
            out.append(e)
    return out
