"""Headline regression: recompute from the census, prove the engine matters.

No census headline constant is a source literal. The expected values come from
the committed ``ceiling_cells.csv``; the sensitivity test is what makes the
snapshot a test rather than a constant.
"""

import ast
import csv
import re
from pathlib import Path

import numpy as np
import pytest

from baccarat_ceiling.census import enumerate_at, weights_at, weighted_quantiles
from baccarat_ceiling.composition import full_shoe
from baccarat_ceiling.ev import ev_batch
from baccarat_ceiling.paths import detect_root
from baccarat_ceiling.tableau import TABLEAU

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_PREFIXES = ("0.431362", "0.418505", "0.106111", "0.849867", "0.334426")
ALLOWED_FILES = {"tests/test_headline.py"}


def _cells() -> list[dict]:
    out_dir, _ = detect_root()
    with (out_dir / "summaries" / "ceiling_cells.csv").open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _row(deck: int, n: int) -> dict:
    return next(r for r in _cells() if int(r["deck"]) == deck and int(r["n_removed"]) == n)


@pytest.fixture(scope="module")
def census():
    comps = enumerate_at(1, 46)
    w = weights_at(1, 46, comps)
    ev = ev_batch(comps, 6)
    best = np.maximum(ev[:, 0], ev[:, 1])
    return comps, w, ev, best


def _headline(weights, best):
    pi = float(np.sum(weights[best > 1e-12]))
    atom = float(np.sum(weights[np.abs(best) <= 1e-12]))
    q99 = float(weighted_quantiles(best, weights, [0.99])[0])
    return pi, atom, q99


def test_headline_recomputed_from_census(census):
    comps, w, ev, best = census
    assert abs(float(w.sum()) - 1.0) <= 1e-12
    pi, atom, q99 = _headline(w, best)
    negative = float(np.sum(w[best < -1e-12]))
    assert abs(pi + atom + negative - 1.0) <= 1e-12
    assert abs(pi + atom - float(np.sum(w[best >= -1e-12]))) <= 1e-12

    full = ev_batch(full_shoe(1)[None, :], 52)[0]
    assert np.max(np.abs(w @ ev - full)) <= 1e-12

    row = _row(1, 46)
    assert pi == pytest.approx(float(row["pi_positive"]), abs=1e-12)
    assert atom == pytest.approx(float(row["atom_zero"]), abs=1e-12)
    assert q99 == pytest.approx(float(row["p99"]), abs=1e-12)
    assert float(best.max()) == pytest.approx(float(row["max_best"]), abs=1e-12)


def test_headline_is_sensitive_to_the_engine(census):
    comps, w, ev, best = census
    pi0, _, q0 = _headline(w, best)

    commissioned = ev_batch(comps, 6, commission=0.06)
    best_c = np.maximum(commissioned[:, 0], commissioned[:, 1])
    pi_c, _, q_c = _headline(w, best_c)
    assert abs(pi_c - pi0) > 1e-6
    assert abs(q_c - q0) > 1e-6

    table = np.array(TABLEAU, dtype=bool)
    table[4, 3] = not table[4, 3]
    flipped = ev_batch(comps, 6, tableau=table)
    best_f = np.maximum(flipped[:, 0], flipped[:, 1])
    pi_f, _, q_f = _headline(w, best_f)
    assert abs(pi_f - pi0) > 1e-6
    assert abs(q_f - q0) > 1e-6


def test_no_census_constant_in_code():
    violations = []
    paths = sorted((ROOT / "src").rglob("*.py")) + sorted((ROOT / "tests").rglob("*.py"))
    for path in paths:
        rel = str(path.relative_to(ROOT))
        if rel in ALLOWED_FILES:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Constant):
                continue
            value = node.value
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                continue
            rendered = f"{value:.6f}"
            if rendered in FORBIDDEN_PREFIXES:
                violations.append(f"{rel}:{node.lineno}: {rendered}")
    assert not violations, violations


def test_atom_and_convention_reported():
    row = _row(1, 46)
    assert "atom_zero" in row and "pi_positive" in row
    atom = float(row["atom_zero"])
    pi = float(row["pi_positive"])
    assert 0.0 < atom < 1.0
    assert pi < pi + atom
    assert 0.0 < pi < 1.0


def test_oracle_max_carries_weight():
    out_dir, _ = detect_root()
    with (out_dir / "summaries" / "ceiling_curve.csv").open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        weight = float(row["K_weight"])
        assert weight > 0.0
        assert np.isfinite(1.0 / weight)
        if int(row["n_removed"]) == 0:
            assert row["label"] == "exact census"
        if int(row["deck"]) >= 2 and int(row["n_removed"]) > 0:
            assert "lower bound" in row["label"]


_NUMBER = re.compile(r"(\d+(?:\.\d+)?)\s*%|±\s*0\.(\d+)")


def _missing_numbers(article: str, corpus: str) -> list[str]:
    missing = []
    for match in _NUMBER.finditer(article):
        is_percent = match.group(1) is not None
        token = match.group(1) if is_percent else "0." + match.group(2)
        candidates = [token]
        if is_percent:
            # A summary stores the fraction (0.884615), the article prints a
            # percentage (88.46%). Check the fraction at the article's precision
            # and at the summary's usual 12-significant-digit rendering.
            places = len(token.split(".")[1]) if "." in token else 0
            fraction = float(token) / 100.0
            candidates.append(f"{fraction:.{places + 2}f}")
            candidates.append(f"{fraction:.6f}")
        if not any(candidate in corpus for candidate in candidates):
            missing.append(token)
    return missing


def test_article_number_checker_can_fail():
    assert _missing_numbers("An edge of 12.34% appears.", "nothing here") == ["12.34"]
    assert _missing_numbers("The interval is 0.43 ±0.05.", "0.43 and 0.05") == []


def test_every_article_number_appears_in_a_summary():
    article_path = ROOT / "ARTICLE.md"
    if not article_path.exists():
        pytest.skip("ARTICLE.md is a Phase C deliverable")
    out_dir, _ = detect_root()
    corpus = "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted((out_dir / "summaries").glob("*"))
        if path.suffix in (".csv", ".json")
    )
    missing = _missing_numbers(article_path.read_text(encoding="utf-8"), corpus)
    assert not missing, f"numbers not found in a committed summary: {missing}"
