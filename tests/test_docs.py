"""Documentation gates: no placeholders, every referenced figure exists.

The traceability table in ``docs/results.md`` is the authority for numbers; this
module only checks the structural guarantees a reader can verify without parsing
prose: no unfilled template markers, no dangling figure links, a complete
reference table, and the article's word budget.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DOCS = [
    ROOT / "README.md",
    ROOT / "ARTICLE.md",
    ROOT / "docs" / "results.md",
    ROOT / "docs" / "references.md",
]
FIGURE_NAMES = [
    "fig1_validation.png",
    "fig2_ceiling_curve.png",
    "fig3_edge_distribution.png",
    "fig4_crossing.png",
    "fig5_betting.png",
    "fig6_kelly.png",
    "fig7_count_vs_oracle.png",
]
PLACEHOLDERS = ("{{", "}}", "Phase A skeleton", "Status: Phase A", "TBD", "TODO")


@pytest.mark.parametrize("path", DOCS, ids=lambda p: p.name)
def test_no_placeholder_markers(path):
    text = path.read_text(encoding="utf-8")
    for marker in PLACEHOLDERS:
        assert marker not in text, f"{path.relative_to(ROOT)} still contains {marker!r}"


def test_all_seven_figures_are_committed():
    for name in FIGURE_NAMES:
        assert (ROOT / "artifacts" / "figures" / name).is_file(), name


@pytest.mark.parametrize("path", DOCS, ids=lambda p: p.name)
def test_referenced_figures_exist(path):
    text = path.read_text(encoding="utf-8")
    refs = set(re.findall(r"artifacts/figures/[A-Za-z0-9_./-]+\.png", text))
    refs.update(
        "artifacts/figures/" + name
        for name in re.findall(r"\b(fig[1-7]_[A-Za-z0-9_]+\.png)\b", text)
    )
    for ref in refs:
        assert (ROOT / ref).is_file(), f"{path.name} references missing {ref}"


def test_article_word_count_in_range():
    text = (ROOT / "ARTICLE.md").read_text(encoding="utf-8")
    words = re.findall(r"[A-Za-z0-9_+.\-]+", text)
    assert 2500 <= len(words) <= 3500, len(words)


def test_article_has_the_headline_with_ci_and_n():
    text = (ROOT / "ARTICLE.md").read_text(encoding="utf-8")
    assert "n = 100,000" in text
    assert "95% CI" in text
    assert "+0.00083 per unit" in text
    assert "+0.00070" in text
    assert "+0.00097" in text
    assert "1.44%" in text
    assert "0.0131%" in text
    assert "4,915" in text
    assert "6.558e-12" in text


def test_references_are_verified_and_have_locators():
    text = (ROOT / "docs" / "references.md").read_text(encoding="utf-8")
    rows = [line for line in text.splitlines() if re.match(r"\| \d+ \|", line)]
    assert 6 <= len(rows) <= 12, len(rows)
    for row in rows:
        assert "2026-11-" in row, row
        assert "https://" in row or "10." in row, row
    assert "Griffin" not in text


def test_results_documents_every_experiment_and_timing():
    text = (ROOT / "docs" / "results.md").read_text(encoding="utf-8")
    for token in (
        "validation gate",
        "full-shoe EV",
        "ceiling cells",
        "crossing search",
        "betting illustration",
        "Kelly grid",
        "count comparison",
        "robustness",
        "stage_timings",
        "Traceability",
        "629.6",
        "20261129",
        "100,000",
    ):
        assert token in text, token
