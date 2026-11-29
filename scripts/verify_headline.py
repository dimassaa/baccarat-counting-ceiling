#!/usr/bin/env python3
"""Recompute the validation gate and headline checks from committed summaries.

This script deliberately does not import ``figures`` or ``report``: it is the
independent path that a figure bug cannot hide behind. It exits non-zero on any
mismatch.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _artifact_root() -> Path:
    full = ROOT / "artifacts" / "summaries" / "ceiling_cells.csv"
    if full.exists():
        return ROOT / "artifacts"
    smoke = ROOT / "artifacts" / "smoke" / "summaries" / "ceiling_cells.csv"
    if smoke.exists():
        return ROOT / "artifacts" / "smoke"
    return ROOT / "artifacts"


def _rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _float(value: str) -> float:
    return float(value)


def _wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Local Wilson interval, duplicated here to keep the verify path independent."""
    if n == 0:
        return 0.0, 1.0
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def check_validation_gate(path: Path) -> list[str]:
    errors: list[str] = []
    rows = _rows(path)
    if len(rows) != 45:
        errors.append(f"validation_gate.csv has {len(rows)} rows, expected 45")
    for i, row in enumerate(rows, start=2):
        engine = _float(row["engine_ev"])
        published = _float(row["published_ev"])
        tol = _float(row["tolerance"])
        diff = abs(engine - published)
        if diff > tol + 1e-15:
            errors.append(f"row {i}: |{engine} - {published}| = {diff} > {tol}")
        if row["pass"] not in ("true", "True", "1"):
            errors.append(f"row {i}: pass={row['pass']!r}")
    return errors


def check_full_shoe(path: Path) -> list[str]:
    errors: list[str] = []
    rows = _rows(path)
    if len(rows) != 5:
        errors.append(f"full_shoe_ev.csv has {len(rows)} rows, expected 5")
        return errors
    for row in rows:
        eb, ep, et = _float(row["ev_banker"]), _float(row["ev_player"]), _float(row["ev_tie"])
        p_b = -(eb + ep) / 0.05
        p_p = ep + p_b
        p_t = (1 + et) / 9
        if abs(p_b + p_p + p_t - 1.0) > 1e-9:
            errors.append(f"deck {row['deck']}: probabilities do not sum to 1")
        if min(p_b, p_p, p_t) < -1e-12 or max(p_b, p_p, p_t) > 1 + 1e-12:
            errors.append(f"deck {row['deck']}: probability outside [0,1]")
    return errors


def check_ceiling(path: Path) -> list[str]:
    errors: list[str] = []
    rows = _rows(path)
    for row in rows:
        p50, p90, p99, p999 = (_float(row[k]) for k in ("p50", "p90", "p99", "p999"))
        atom, pi = _float(row["atom_zero"]), _float(row["pi_positive"])
        if not (p50 <= p90 + 1e-12 <= p99 + 1e-12 <= p999 + 1e-12):
            errors.append(f"deck {row['deck']} n={row['n_removed']}: quantiles not ordered")
        if not (-1e-12 <= atom <= 1 + 1e-12 and -1e-12 <= pi <= 1 + 1e-12):
            errors.append(f"deck {row['deck']} n={row['n_removed']}: mass outside [0,1]")
        if atom + pi > 1 + 1e-9:
            errors.append(f"deck {row['deck']} n={row['n_removed']}: atom+pi > 1")
        if row["method"] != "census":
            lo, hi = _float(row["pi_lo"]), _float(row["pi_hi"])
            if not (lo - 1e-12 <= pi <= hi + 1e-12):
                errors.append(f"deck {row['deck']} n={row['n_removed']}: pi outside interval")
    return errors


def check_crossing(curve_path: Path, crossing_path: Path) -> list[str]:
    errors: list[str] = []
    curve = _rows(curve_path)
    crossing = _rows(crossing_path)
    by_deck: dict[tuple[str, str], list[tuple[float, float]]] = {}
    for row in curve:
        by_deck.setdefault((row["deck"], "0.99"), []).append(
            (_float(row["penetration_achieved"]), _float(row["Q_p99"]))
        )
    for row in crossing:
        if row["q"] != "0.99" or row["exists"] not in ("true", "True", "1"):
            continue
        p_star = _float(row["p_star"])
        if row["method"] == "bisection":
            lo, hi = _float(row["p_star_lo"]), _float(row["p_star_hi"])
            if not (0.0 <= lo <= p_star + 1e-12 and p_star <= hi + 1e-12 <= 1.0):
                errors.append(f"deck {row['deck']}: bisection bracket does not contain p*")
            continue
        points = sorted(by_deck.get((row["deck"], "0.99"), []))
        expected = next((p for p, q in points if q > 0), None)
        if expected is None:
            errors.append(f"deck {row['deck']}: crossing exists but no positive grid Q99")
        elif abs(expected - p_star) > 1e-12:
            errors.append(
                f"deck {row['deck']}: crossing {row['p_star']} != grid {expected}"
            )
    return errors


def check_count_comparison(path: Path) -> list[str]:
    errors: list[str] = []
    for row in _rows(path):
        oracle = _float(row["oracle_pi_positive"])
        linear = _float(row["linear_count_pi"])
        ratio = _float(row["ratio"])
        if linear <= 0:
            errors.append("linear_count_pi must be positive")
        elif abs(oracle / linear - ratio) > 1e-9 * max(1.0, abs(ratio)):
            errors.append(f"deck {row['deck']}: ratio does not recompute from its parts")
    return errors


def check_expected(root: Path) -> list[str]:
    expected_path = root / "expected" / "headline.json"
    if not expected_path.exists():
        return []
    errors: list[str] = []
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    cells = _rows(root / "summaries" / "ceiling_cells.csv")
    index = {(r["deck"], r["n_removed"]): r for r in cells}
    for key, targets in expected.items():
        deck, n = key.split(":")
        row = index.get((deck, n))
        if row is None:
            errors.append(f"expected cell {key} missing from ceiling_cells.csv")
            continue
        for column, target in targets.items():
            got = _float(row[column])
            if abs(got - float(target)) > 1e-12:
                errors.append(f"cell {key} {column}: {got} != committed {target}")
    return errors


def main() -> int:
    root = _artifact_root()
    summaries = root / "summaries"
    checks = [
        ("validation_gate", check_validation_gate, (summaries / "validation_gate.csv",)),
        ("full_shoe_ev", check_full_shoe, (summaries / "full_shoe_ev.csv",)),
        ("ceiling_cells", check_ceiling, (summaries / "ceiling_cells.csv",)),
        (
            "crossing",
            check_crossing,
            (summaries / "ceiling_curve.csv", summaries / "crossing.csv"),
        ),
        ("count_comparison", check_count_comparison, (summaries / "count_comparison.csv",)),
        ("expected", check_expected, (root,)),
    ]
    errors: list[str] = []
    ran = 0
    for name, fn, args in checks:
        if all(isinstance(a, Path) and not a.exists() for a in args):
            print(f"skip {name}: no committed summary")
            continue
        if any(isinstance(a, Path) and not a.exists() for a in args):
            errors.append(f"{name}: partially missing inputs")
            continue
        ran += 1
        found = fn(*args)
        if found:
            errors.extend(f"{name}: {e}" for e in found)
        else:
            print(f"ok   {name}")
    if errors:
        for e in errors:
            print(f"FAIL {e}", file=sys.stderr)
        return 1
    if ran == 0:
        print("FAIL no summaries found", file=sys.stderr)
        return 1
    print(f"verified {ran} checks in {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
