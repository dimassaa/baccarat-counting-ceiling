"""Campaign driver: config, artifact layout, and the ceiling summaries.

The driver is deliberately explicit about the smoke/full difference. Smoke uses
smaller samples and a grid-resolution crossing; it is labelled everywhere and
never presented as the campaign.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import subprocess
import sys
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from . import __version__
from .ceiling import (
    DECKS,
    PENETRATIONS,
    bisection_crossing,
    cell,
    crossing_from_points,
    curve_row,
    depth,
    quantile_function,
    tie_row,
)
from .census import count_at
from .composition import caps
from .ev import ev_batch
from .summary_io import write_csv
from .validation import COLUMNS as GATE_COLUMNS
from .validation import report_rows, run_gate

ROOT = Path(__file__).resolve().parents[2]
SUMMARIES = "summaries"
FIGURES = "figures"
REPORTS = "reports"

CEILING_CELL_COLUMNS = [
    "deck",
    "penetration_nominal",
    "penetration_achieved",
    "n_removed",
    "method",
    "coverage",
    "mean_best",
    "sd_best",
    "p50",
    "p90",
    "p99",
    "p999",
    "atom_zero",
    "pi_positive",
    "pi_lo",
    "pi_hi",
    "max_best",
    "max_best_weight",
    "max_best_at_M_half",
    "p99_lo",
    "p99_hi",
]

CURVE_COLUMNS = [
    "deck",
    "n_removed",
    "penetration_achieved",
    "Q_p50",
    "Q_p90",
    "Q_p99",
    "Q_p999",
    "atom_zero",
    "pi_positive",
    "pi_lo",
    "pi_hi",
    "K_support_max",
    "K_weight",
    "label",
    "Q_p99_lo",
    "Q_p99_hi",
]

TIE_COLUMNS = [
    "deck",
    "penetration_achieved",
    "n_removed",
    "method",
    "mean_tie",
    "p50",
    "p90",
    "p99",
    "p999",
    "pi_tie_positive",
    "pi_tie_lo",
    "pi_tie_hi",
    "max_tie",
    "max_tie_weight",
    "degenerate_stub_E",
    "degenerate_stub_weight",
]

CROSSING_COLUMNS = [
    "deck",
    "q",
    "p_star",
    "p_star_lo",
    "p_star_hi",
    "n_star",
    "method",
    "exists",
]

QUANTILE_COLUMNS = [
    "n_removed",
    "penetration_achieved",
    "q",
    "quantile",
    "method",
]

FULL_SHOE_COLUMNS = ["deck", "ev_banker", "ev_player", "ev_tie", "p_banker", "p_player", "p_tie"]

COUNT_COLUMNS = [
    "deck",
    "penetration",
    "oracle_pi_positive",
    "oracle_lo",
    "oracle_hi",
    "linear_count_pi",
    "ratio",
    "instrument_note",
]

BETTING_COLUMNS = [
    "strategy",
    "trials",
    "hands",
    "mean_ev",
    "terminal_mean",
    "terminal_p05",
    "terminal_p95",
    "H_ruin",
    "total_staked",
    "stake_cap_binds_at",
]

ECDF_COLUMNS = ["strategy", "bankroll", "ecdf"]

KELLY_COLUMNS = ["edge", "payoff", "f_star", "G_f_star", "eps", "G_with_error", "eps_zero_growth"]

ROBUST_COLUMNS = ["check", "metric", "cell", "value", "reference", "agrees"]


def build_config(smoke: bool) -> dict:
    """The single source of the run's design; its digest identifies the run."""
    config = {
        "schema_version": 1,
        "package_version": __version__,
        "smoke": smoke,
        "master_seed": 20261129,
        "sim_seed": 20261130,
        "decks": list(DECKS),
        "penetrations": [0.0, *PENETRATIONS],
        "chunk_size": 5000 if not smoke else 1000,
        "bootstrap_B": 2000 if not smoke else 200,
        "bisection_M": 20000,
        "bisection_steps": 7,
        "betting_hands": 1_000_000 if not smoke else 10_000,
        "betting_blocks": 100 if not smoke else 10,
        "oracle_hands": 100_000 if not smoke else 1_000,
        "oracle_blocks": 10,
        "initial_bankroll": 1000.0,
        "M": 100_000 if not smoke else 2000,
    }
    if smoke:
        config["cell_specs"] = [
            (1, 0.0, "census", None),
            (1, 0.25, "mc", 20_000),
            (1, 0.5, "mc", 3_000),
            (1, 0.75, "mc", 3_000),
            (1, 0.9, "census", None),
            (2, 0.25, "mc", 2_000),
            (2, 0.5, "mc", 2_000),
            (2, 0.75, "mc", 2_000),
            (2, 0.9, "mc", 2_000),
            (4, 0.9, "mc", 2_000),
            (6, 0.9, "mc", 2_000),
            (8, 0.25, "mc", 2_000),
            (8, 0.5, "mc", 2_000),
            (8, 0.75, "mc", 2_000),
            (8, 0.9, "mc", 2_000),
        ]
    else:
        specs = []
        for decks in DECKS:
            specs.append((decks, 0.0, "census", None))
            for p in PENETRATIONS:
                mode = "census" if decks == 1 else "mc"
                specs.append((decks, p, mode, 100_000 if mode == "mc" else None))
        config["cell_specs"] = specs
    return config


def config_digest(config: dict) -> str:
    canonical = json.dumps(config, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def artifact_dirs(smoke: bool) -> tuple[Path, Path]:
    """Return ``(artifact_root, reports_root)`` for the run."""
    if smoke:
        out = ROOT / "artifacts" / "smoke"
        return out, out / REPORTS
    return ROOT / "artifacts", ROOT / REPORTS


def _seed_key(decks: int, p: float):
    return (DECKS.index(decks), PENETRATIONS.index(p))


def write_full_shoe(out_dir: Path) -> list[dict]:
    rows = []
    for decks in DECKS:
        ev = ev_batch(caps(decks)[None, :], 52 * decks)[0]
        eb, ep, et = (float(x) for x in ev)
        p_b = -(eb + ep) / 0.05
        p_p = ep + p_b
        p_t = (1.0 + et) / 9.0
        rows.append(
            {
                "deck": decks,
                "ev_banker": eb,
                "ev_player": ep,
                "ev_tie": et,
                "p_banker": p_b,
                "p_player": p_p,
                "p_tie": p_t,
            }
        )
    write_csv(out_dir / SUMMARIES / "full_shoe_ev.csv", FULL_SHOE_COLUMNS, rows)
    return rows


def build_ceiling(
    config: dict, out_dir: Path, workers: int
) -> tuple[list[dict], list[dict], dict, int]:
    summaries: list[dict] = []
    curves: list[dict] = []
    ties: list[dict] = []
    extremes: dict[str, list[dict]] = {}
    quantiles: list[dict] = []
    timings: dict[str, float] = {}
    chunk_count = 0

    for decks, p, mode, M in config["cell_specs"]:
        key = f"d{decks}_p{p:g}"
        n = depth(decks, p)
        if mode == "census":
            chunk_count += max(1, math.ceil(count_at(decks, n) / config["chunk_size"]))
        else:
            chunk_count += max(1, math.ceil(M / config["chunk_size"]))
        t0 = time.perf_counter()
        result = cell(
            decks,
            p,
            M=M,
            mode=mode,
            master_seed=config["master_seed"],
            chunk_size=config["chunk_size"],
            workers=workers,
            seed_key=_seed_key(decks, p),
            bootstrap_B=config["bootstrap_B"],
        )
        timings[key] = time.perf_counter() - t0
        summaries.append(asdict(result.summary))
        curves.append(curve_row(result))
        ties.append(tie_row(result))
        extremes[f"{decks}:{result.summary.n_removed}"] = result.extremes
        if decks == 1 and result.summary.method == "census":
            quantiles.extend(quantile_function(result))
        del result

    write_csv(out_dir / SUMMARIES / "ceiling_cells.csv", CEILING_CELL_COLUMNS, summaries)
    write_csv(out_dir / SUMMARIES / "ceiling_curve.csv", CURVE_COLUMNS, curves)
    write_csv(out_dir / SUMMARIES / "tie_cells.csv", TIE_COLUMNS, ties)
    write_csv(out_dir / SUMMARIES / "quantiles_1deck.csv", QUANTILE_COLUMNS, quantiles)
    (out_dir / SUMMARIES / "extremes.json").write_text(
        json.dumps(extremes, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return summaries, curves, timings, chunk_count


def build_crossing(
    config: dict,
    curves: list[dict],
    out_dir: Path,
    workers: int,
) -> list[dict]:
    by_deck: dict[int, list[dict]] = {}
    for row in curves:
        by_deck.setdefault(int(row["deck"]), []).append(row)

    rows: list[dict] = []
    for decks in DECKS:
        deck_rows = sorted(by_deck.get(decks, []), key=lambda r: r["penetration_achieved"])
        if not deck_rows:
            continue
        for q, column in (("0.5", "Q_p50"), ("0.99", "Q_p99"), ("K", "K_support_max")):
            points = [(r["penetration_achieved"], r[column], r["n_removed"]) for r in deck_rows]
            grid = crossing_from_points(
                points, q_label=q, method="census_grid" if decks == 1 else "smoke_grid"
            )
            if not config["smoke"] and decks > 1:
                # Bisection on n at the first bracket the grid exposes.
                bracket = _bisect_deck(config, decks, q, deck_rows, column, workers)
                if bracket is not None:
                    grid = bracket
            rows.append({"deck": decks, **grid})
    write_csv(out_dir / SUMMARIES / "crossing.csv", CROSSING_COLUMNS, rows)
    return rows


def _bisect_deck(config, decks, q, deck_rows, column, workers):
    """Bisect a quantile crossing between adjacent grid cells, if bracketed."""
    positive = [r for r in deck_rows if r[column] > 0]
    if not positive:
        return None
    first = positive[0]
    before = [r for r in deck_rows if r["penetration_achieved"] < first["penetration_achieved"]]
    if not before:
        return None
    lo_row = before[-1]
    lo_p = lo_row["penetration_achieved"]
    hi_p = first["penetration_achieved"]
    step = {"n": 0}

    def evaluate(p):
        step["n"] += 1
        result = cell(
            decks,
            p,
            M=config["bisection_M"],
            mode="mc",
            master_seed=config["master_seed"],
            chunk_size=config["bisection_M"],
            workers=workers,
            seed_key=(DECKS.index(decks), 99, step["n"]),
            bootstrap_B=config["bootstrap_B"],
        )
        value = getattr(result.summary, column.replace("Q_p", "p").replace("K_support_max", "max_best"))
        return value, result.summary.n_removed

    row = bisection_crossing(
        decks,
        float(q) if q != "K" else 1.0,
        evaluate,
        lo_p=lo_p,
        hi_p=hi_p,
        tol=0.01,
        max_steps=config["bisection_steps"],
    )
    row["q"] = q
    row["method"] = "bisection"
    return row


def write_count_comparison(curves: list[dict], out_dir: Path) -> list[dict]:
    published_linear = 0.000131
    rows = []
    for row in curves:
        if abs(row["penetration_achieved"] - 23 / 26) > 1e-9 and row["deck"] == 1:
            continue
        if row["deck"] != 1 and row["n_removed"] != depth(int(row["deck"]), 0.9):
            continue
        oracle = row["pi_positive"]
        rows.append(
            {
                "deck": row["deck"],
                "penetration": row["penetration_achieved"],
                "oracle_pi_positive": oracle,
                "oracle_lo": row["pi_lo"],
                "oracle_hi": row["pi_hi"],
                "linear_count_pi": published_linear,
                "ratio": oracle / published_linear,
                "instrument_note": (
                    "oracle: exact composition, better of Banker/Player, one depth; "
                    "published: one linear count, Banker only, 8 decks, all hands; "
                    "different objects, ratio descriptive only"
                ),
            }
        )
    write_csv(out_dir / SUMMARIES / "count_comparison.csv", COUNT_COLUMNS, rows)
    return rows


def write_manifest(
    config: dict,
    out_dir: Path,
    reports_dir: Path,
    timings: dict,
    chunk_count: int,
    command: str,
) -> dict:
    def sha(path: Path) -> str:
        h = hashlib.sha256()
        with path.open("rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                h.update(block)
        return h.hexdigest()

    artifacts = {}
    for base in (out_dir, reports_dir):
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file() and path.name != "manifest.json":
                artifacts[str(path.relative_to(ROOT))] = sha(path)

    def git(*args):
        try:
            return subprocess.run(
                ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
            ).stdout.strip()
        except Exception:
            return ""

    manifest = {
        "schema_version": 1,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "master_seed": config["master_seed"],
        "config": config,
        "config_digest": config_digest(config),
        "prereg_sha": git("log", "-1", "--format=%H", "--", "docs/preregistration.md"),
        "git_commit": git("rev-parse", "HEAD"),
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
        "platform": platform.platform(),
        "commands": [command],
        "chunk_count": chunk_count,
        "cell_timings": timings,
        "artifacts": artifacts,
        "smoke": config["smoke"],
        "full": not config["smoke"],
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def run(smoke: bool = False, workers: int = 1, command: str | None = None) -> int:
    """Run the gate, the ceiling cells, and the crossing summaries."""
    config = build_config(smoke)
    out_dir, reports_dir = artifact_dirs(smoke)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / SUMMARIES).mkdir(parents=True, exist_ok=True)
    (out_dir / FIGURES).mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    started = time.perf_counter()
    gate = run_gate()
    write_csv(out_dir / SUMMARIES / "validation_gate.csv", GATE_COLUMNS, report_rows(gate))
    if not gate.passed:
        print("validation gate FAILED; no summaries written", file=sys.stderr)
        return 2

    write_full_shoe(out_dir)
    summaries, curves, timings, chunk_count = build_ceiling(config, out_dir, workers)
    crossing = build_crossing(config, curves, out_dir, workers)
    write_count_comparison(curves, out_dir)
    write_manifest(
        config,
        out_dir,
        reports_dir,
        timings,
        chunk_count,
        command or " ".join(sys.argv),
    )
    elapsed = time.perf_counter() - started
    print(
        f"{'smoke' if smoke else 'full'} run: {len(summaries)} cells, "
        f"{len(crossing)} crossings, {elapsed:.1f}s, out={out_dir}"
    )
    return 0
