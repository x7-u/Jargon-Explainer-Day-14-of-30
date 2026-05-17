"""Day 14. Charts for the jargon explainer.

Two PNGs per run:
  1. category_mix.png       horizontal stacked bar: hits per category
  2. density.png            jargon hits per 100 words, with a single bar
                            and a target reference line
"""
from __future__ import annotations

import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402

log = logging.getLogger(__name__)

# Highlighter palette: each glossary category gets a distinct hue.
CANVAS = "#FCFAF3"
INK    = "#1A1A1A"
GREY   = "#888888"

CATEGORY_COLOURS = {
    "bonds":             "#F4C430",   # saffron yellow
    "equities":          "#3FA796",   # teal green
    "derivatives":       "#E76F51",   # coral red
    "ratios":            "#5A6BC9",   # indigo blue
    "accounting":        "#7BC74D",   # apple green
    "macro":             "#9B5DE5",   # violet
    "valuation":         "#F08080",   # light red
    "corporate_finance": "#2C5282",   # navy
    "risk":              "#D62828",   # warning red
    "funds":             "#F57C00",   # tangerine
    "credit":            "#8E5A4C",   # brown
    "regulatory":        "#264653",   # dark teal
    "saas":              "#FF66B3",   # bright pink
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": INK,
    "axes.linewidth": 1.2,
    "axes.facecolor": CANVAS,
    "figure.facecolor": CANVAS,
    "savefig.facecolor": CANVAS,
    "xtick.color": INK,
    "ytick.color": INK,
    "axes.labelcolor": INK,
    "axes.titlecolor": INK,
    "grid.color": "#D9D6CC",
    "grid.linewidth": 0.7,
})


def render_category_mix(
    *, category_counts: dict[str, int], out_path: Path,
) -> None:
    if not category_counts:
        fig, ax = plt.subplots(figsize=(8, 3.5), dpi=140)
        ax.text(0.5, 0.5, "no jargon found",
                ha="center", va="center", color=GREY, fontsize=14)
        ax.set_axis_off()
        fig.savefig(out_path)
        plt.close(fig)
        return

    items = sorted(category_counts.items(), key=lambda kv: -kv[1])
    labels = [k for k, _ in items]
    counts = [v for _, v in items]
    colours = [CATEGORY_COLOURS.get(k, GREY) for k in labels]

    fig, ax = plt.subplots(figsize=(9, max(2.8, 0.55 * len(labels) + 1.6)), dpi=140)
    y = list(range(len(labels)))
    ax.barh(y, counts, color=colours, edgecolor=INK, linewidth=1.0)
    ax.set_yticks(y)
    ax.set_yticklabels([k.replace("_", " ").title() for k in labels])
    ax.invert_yaxis()
    ax.set_xlabel("Hits in this text")
    ax.set_title("Jargon by category")
    ax.grid(axis="x", linestyle="--", linewidth=0.6)

    # Annotate each bar with the count
    for yi, c in zip(y, counts):
        ax.text(c + max(counts) * 0.02, yi, str(c), va="center",
                fontsize=10, color=INK)

    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def render_density(
    *, density_per_100w: float | None, total_hits: int, total_words: int,
    out_path: Path,
) -> None:
    fig, ax = plt.subplots(figsize=(9, 2.4), dpi=140)
    if density_per_100w is None:
        ax.text(0.5, 0.5, "no text to score",
                ha="center", va="center", color=GREY, fontsize=14)
        ax.set_axis_off()
        fig.savefig(out_path)
        plt.close(fig)
        return

    xmax = max(15.0, density_per_100w * 1.4)
    ax.barh([0], [density_per_100w],
            color=CATEGORY_COLOURS["bonds"],   # saffron (the highlighter colour)
            edgecolor=INK, linewidth=1.4, height=0.5)
    ax.axvline(5.0, color=GREY, linestyle="--", linewidth=1.0)
    ax.text(5.0, 0.55, "5 / 100 words", color=GREY, fontsize=9, ha="center")
    ax.set_xlim(0, xmax)
    ax.set_yticks([])
    ax.set_xlabel("Jargon hits per 100 words")
    ax.set_title(
        f"Density: {density_per_100w:.1f} per 100 words "
        f"({total_hits} hits in {total_words} words)"
    )
    ax.grid(axis="x", linestyle="--", linewidth=0.6)

    # Annotate the bar
    ax.text(density_per_100w + xmax * 0.01, 0,
            f"{density_per_100w:.1f}", va="center",
            fontsize=12, fontweight="bold", color=INK)

    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)
