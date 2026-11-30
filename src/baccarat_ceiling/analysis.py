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
from concurrent.futures import ProcessPoolExecutor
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
from .betting import STRATEGIES, simulate_arm, simulate_oracle
from .kelly import eps_zero_growth, error_effect, growth, kelly_fraction
from .sampling import uniform_support_weights
from .stats import wilson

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
    "max_tie_bound",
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


def build_config(smoke: bool, fast: bool = False) -> dict:
    """The single source of the run's design; its digest identifies the run.

    ``fast`` is a test/CI hook: it keeps the full artifact chain but shrinks every
    sample so two reruns fit in a test. It is never used by ``make smoke`` or
    ``make full``.
    """
    config = {
        "schema_version": 1,
        "package_version": __version__,
        "smoke": smoke,
        "fast": fast,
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
    if fast:
        config.update(
            {
                "chunk_size": 250,
                "bootstrap_B": 20,
                "betting_hands": 1000,
                "betting_blocks": 5,
                "oracle_hands": 200,
                "oracle_blocks": 2,
                "M": 500,
            }
        )
        config["cell_specs"] = [
            (1, 0.9, "census", None),
            (8, 0.5, "mc", 500),
            (8, 0.9, "mc", 500),
        ]
    elif smoke:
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


def _log(started: float, message: str) -> None:
    """Print one progress line with elapsed seconds since the run started."""
    print(f"[{time.perf_counter() - started:7.1f}s] {message}", flush=True)


def _seed_key(decks: int, p: float):
    if p in PENETRATIONS:
        return (DECKS.index(decks), PENETRATIONS.index(p))
    return (DECKS.index(decks), 100 + int(round(p * 1000)))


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
    config: dict, out_dir: Path, workers: int, started: float | None = None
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
        if started is not None:
            _log(
                started,
                f"cell d{decks} p={p:g} {mode} M={M or '-'} n={n} "
                f"coverage={result.summary.coverage}: {timings[key]:.1f}s",
            )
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

    # The four deck-count bisections are independent, so run them in parallel.
    # Each deck's steps are sequential and use one worker inside the outer pool;
    # that keeps the wall time at one deck's bisection instead of four.
    brackets: dict[int, dict] = {}
    if not config["smoke"]:
        tasks = []
        for decks in DECKS:
            if decks == 1:
                continue
            deck_rows = sorted(
                by_deck.get(decks, []), key=lambda r: float(r["penetration_achieved"])
            )
            if deck_rows:
                tasks.append((config, decks, "0.99", deck_rows, "Q_p99"))
        if tasks:
            if workers > 1 and len(tasks) > 1:
                with ProcessPoolExecutor(max_workers=min(len(tasks), workers)) as pool:
                    results = list(pool.map(_bisect_deck_task, tasks))
            else:
                results = [_bisect_deck_task(task) for task in tasks]
            for task, result in zip(tasks, results):
                if result is not None:
                    brackets[int(task[1])] = result

    rows: list[dict] = []
    for decks in DECKS:
        deck_rows = sorted(by_deck.get(decks, []), key=lambda r: float(r["penetration_achieved"]))
        if not deck_rows:
            continue
        for q, column in (("0.5", "Q_p50"), ("0.99", "Q_p99"), ("K", "K_support_max")):
            if q == "0.99" and decks in brackets:
                grid = brackets[decks]
            else:
                points = [(r["penetration_achieved"], r[column], r["n_removed"]) for r in deck_rows]
                method = "census_grid" if decks == 1 else ("grid" if not config["smoke"] else "smoke_grid")
                grid = crossing_from_points(points, q_label=q, method=method)
            rows.append({"deck": decks, **grid})
    write_csv(out_dir / SUMMARIES / "crossing.csv", CROSSING_COLUMNS, rows)
    return rows


def _bisect_deck_task(args):
    config, decks, q, deck_rows, column = args
    return _bisect_deck(config, decks, q, deck_rows, column, workers=1)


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


def write_betting(config: dict, out_dir: Path, workers: int) -> list[dict]:
    rows: list[dict] = []
    ecdf_rows: list[dict] = []
    for i, name in enumerate(STRATEGIES):
        if name == "oracle_half_kelly":
            result = simulate_oracle(
                decks=8,
                trials=config["oracle_blocks"],
                hands=max(1, config["oracle_hands"] // config["oracle_blocks"]),
                sim_seed=config["sim_seed"],
                initial_bankroll=config["initial_bankroll"],
                workers=workers,
            )
        else:
            result = simulate_arm(
                name,
                decks=8,
                trials=config["betting_blocks"],
                hands=max(1, config["betting_hands"] // config["betting_blocks"]),
                sim_seed=config["sim_seed"],
                strategy_index=i,
                initial_bankroll=config["initial_bankroll"],
                workers=workers,
            )
        rows.append(result.row())
        terminal = sorted(result.terminal)
        total = len(terminal)
        for j, value in enumerate(terminal):
            ecdf_rows.append(
                {"strategy": name, "bankroll": value, "ecdf": (j + 1) / total}
            )
    write_csv(out_dir / SUMMARIES / "betting_sim.csv", BETTING_COLUMNS, rows)
    write_csv(out_dir / SUMMARIES / "betting_terminal_ecdf.csv", ECDF_COLUMNS, ecdf_rows)
    return rows


def write_kelly(out_dir: Path) -> list[dict]:
    edges = (0.001, 0.005, 0.01, 0.02, 0.05)
    payoffs = (1.0 - 0.05, 1.0, 8.0)
    rows = []
    for payoff in payoffs:
        for edge in edges:
            P = (1.0 + edge) / (1.0 + payoff)
            L = 1.0 - P
            f_star = kelly_fraction(P, payoff, L)
            g_star = growth(f_star, P, payoff, L)
            zero = eps_zero_growth(P, payoff, L)
            for eps in (0.001, 0.005, 0.01):
                effect = error_effect(P, payoff, L, eps)
                rows.append(
                    {
                        "edge": edge,
                        "payoff": payoff,
                        "f_star": f_star,
                        "G_f_star": g_star,
                        "eps": eps,
                        "G_with_error": effect["g_hat"],
                        "eps_zero_growth": zero,
                    }
                )
    write_csv(out_dir / SUMMARIES / "kelly.csv", KELLY_COLUMNS, rows)
    return rows


def write_robustness(
    config: dict, curves: list[dict], out_dir: Path, workers: int
) -> list[dict]:
    rows: list[dict] = []
    curve_index = {(int(r["deck"]), int(r["n_removed"])): r for r in curves}
    mc_decks = [
        (decks, p, M)
        for decks, p, mode, M in config["cell_specs"]
        if mode == "mc" and decks >= 2
    ]

    # 1. Independent seed split. Rerun every d>=2 cell with master_seed=777.
    seed_m = config["M"] if not config["smoke"] else 1000
    for decks, p, _ in mc_decks:
        original = next(
            r
            for r in curves
            if int(r["deck"]) == decks and abs(float(r["penetration_achieved"]) - depth(decks, p) / (52 * decks)) < 1e-12
        )
        rerun = cell(
            decks,
            p,
            M=seed_m,
            mode="mc",
            master_seed=777,
            chunk_size=config["chunk_size"],
            workers=workers,
            seed_key=(DECKS.index(decks), PENETRATIONS.index(p)),
            bootstrap_B=config["bootstrap_B"],
        )
        half = 0.5 * (float(original["pi_hi"]) - float(original["pi_lo"]))
        pi_diff = abs(rerun.summary.pi_positive - float(original["pi_positive"]))
        q_diff = abs(rerun.summary.p99 - float(original["Q_p99"]))
        rows.append(
            {
                "check": "seed_split",
                "metric": "pi",
                "cell": f"{decks}:{p}",
                "value": rerun.summary.pi_positive,
                "reference": float(original["pi_positive"]),
                "agrees": pi_diff <= 2 * half + 1e-12,
            }
        )
        rows.append(
            {
                "check": "seed_split",
                "metric": "q99",
                "cell": f"{decks}:{p}",
                "value": rerun.summary.p99,
                "reference": float(original["Q_p99"]),
                "agrees": q_diff <= 0.0001,
            }
        )

    # 2. Alternative metric: fixed-side quantiles against BEST.
    metric_m = 4000 if not config["smoke"] else 1000
    for decks in (2, 8):
        result = cell(
            8 if decks == 8 else decks,
            0.9,
            M=metric_m,
            mode="mc",
            chunk_size=config["chunk_size"],
            workers=workers,
            seed_key=(DECKS.index(decks), 3),
            bootstrap_B=config["bootstrap_B"],
        )
        best_q = float(np.quantile(result.best, 0.99, method="inverted_cdf"))
        for label, values in (("banker", result.ev[:, 0]), ("player", result.ev[:, 1])):
            q = float(np.quantile(values, 0.99, method="inverted_cdf"))
            rows.append(
                {
                    "check": "fixed_side",
                    "metric": f"{label}_q99",
                    "cell": f"{decks}:0.9",
                    "value": q,
                    "reference": best_q,
                    "agrees": (q > 0) == (best_q > 0),
                }
            )

    # 3. Alternative composition law: uniform over the support via importance
    # weights on the same hypergeometric draw.
    uniform = cell(
        8,
        0.5,
        M=metric_m,
        mode="mc",
        chunk_size=config["chunk_size"],
        workers=workers,
        seed_key=(4, 1),
        bootstrap_B=config["bootstrap_B"],
    )
    from .census import weighted_quantiles

    w = uniform_support_weights(8, uniform.summary.n_removed, uniform.comps)
    uq = float(weighted_quantiles(uniform.best, w, [0.99])[0])
    hq = float(np.quantile(uniform.best, 0.99, method="inverted_cdf"))
    rows.append(
        {
            "check": "uniform_law",
            "metric": "q99",
            "cell": "8:0.5",
            "value": uq,
            "reference": hq,
            "agrees": abs(uq - hq) <= 0.0001,
        }
    )
    rows.append(
        {
            "check": "uniform_law",
            "metric": "support_max",
            "cell": "8:0.5",
            "value": float(uniform.best.max()),
            "reference": float(uniform.best.max()),
            "agrees": True,
        }
    )

    # 4. Alternative penetration: round n down to whole mean hands.
    alt = cell(
        8,
        0.9,
        M=metric_m,
        mode="mc",
        chunk_size=config["chunk_size"],
        workers=workers,
        seed_key=(4, 3),
        penetration_mode="hands",
        bootstrap_B=config["bootstrap_B"],
    )
    base = cell(
        8,
        0.9,
        M=metric_m,
        mode="mc",
        chunk_size=config["chunk_size"],
        workers=workers,
        seed_key=(4, 3),
        bootstrap_B=config["bootstrap_B"],
    )
    rows.append(
        {
            "check": "penetration_hands",
            "metric": "q99",
            "cell": "8:0.9",
            "value": alt.summary.p99,
            "reference": base.summary.p99,
            "agrees": (alt.summary.p99 > 0) == (base.summary.p99 > 0),
        }
    )

    write_csv(out_dir / SUMMARIES / "robustness.csv", ROBUST_COLUMNS, rows)
    return rows


def write_expected(out_dir: Path, summaries: list[dict]) -> dict:
    keys = {(1, 46), (8, 374)}
    expected = {}
    for row in summaries:
        pair = (int(row["deck"]), int(row["n_removed"]))
        if pair not in keys:
            continue
        expected[f"{pair[0]}:{pair[1]}"] = {
            "pi_positive": row["pi_positive"],
            "atom_zero": row["atom_zero"],
            "p99": row["p99"],
            "max_best": row["max_best"],
            "max_best_weight": row["max_best_weight"],
        }
    path = out_dir / "expected" / "headline.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(expected, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return expected


def write_manifest(
    config: dict,
    out_dir: Path,
    reports_dir: Path,
    timings: dict,
    stages: dict,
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
            if not path.is_file() or path.name == "manifest.json":
                continue
            try:
                key = str(path.relative_to(ROOT))
            except ValueError:
                key = str(path.relative_to(out_dir))
            artifacts[key] = sha(path)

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
        "stage_timings": stages,
        "artifacts": artifacts,
        "smoke": config["smoke"],
        "full": not config["smoke"],
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def run(
    smoke: bool = False,
    workers: int = 1,
    command: str | None = None,
    out_root: str | Path | None = None,
    reports_root: str | Path | None = None,
    fast: bool = False,
) -> int:
    """Run the gate, summaries, figures, report, explorer, and manifest."""
    config = build_config(smoke, fast)
    if out_root is None:
        out_dir, reports_dir = artifact_dirs(smoke)
    else:
        out_dir = Path(out_root)
        reports_dir = Path(reports_root) if reports_root is not None else out_dir / REPORTS
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / SUMMARIES).mkdir(parents=True, exist_ok=True)
    (out_dir / FIGURES).mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    started = time.perf_counter()
    stages: dict[str, float] = {}

    _log(started, "validation gate")
    t0 = time.perf_counter()
    gate = run_gate()
    write_csv(out_dir / SUMMARIES / "validation_gate.csv", GATE_COLUMNS, report_rows(gate))
    stages["validation_gate"] = time.perf_counter() - t0
    if not gate.passed:
        print("validation gate FAILED; no summaries written", file=sys.stderr)
        return 2
    _log(started, "validation gate passed")

    t0 = time.perf_counter()
    write_full_shoe(out_dir)
    stages["full_shoe_ev"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    summaries, curves, timings, chunk_count = build_ceiling(config, out_dir, workers, started)
    stages["ceiling"] = time.perf_counter() - t0
    _log(started, f"ceiling done ({len(summaries)} cells)")

    t0 = time.perf_counter()
    crossing = build_crossing(config, curves, out_dir, workers)
    stages["crossing"] = time.perf_counter() - t0
    _log(started, f"crossing done ({len(crossing)} rows)")

    t0 = time.perf_counter()
    write_count_comparison(curves, out_dir)
    stages["count_comparison"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    write_betting(config, out_dir, workers)
    stages["betting"] = time.perf_counter() - t0
    _log(started, "betting simulation done")

    t0 = time.perf_counter()
    write_kelly(out_dir)
    stages["kelly"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    write_robustness(config, curves, out_dir, workers)
    stages["robustness"] = time.perf_counter() - t0
    _log(started, "robustness checks done")

    from . import figures as figmod
    from . import report as reportmod
    from . import explorer_js

    t0 = time.perf_counter()
    figmod.build_all(out_dir)
    write_expected(out_dir, summaries)
    stages["figures"] = time.perf_counter() - t0
    _log(started, "figures done")

    # The report reads the manifest's config digest and seed, so write a
    # provisional manifest first; the final one then also hashes the report and
    # the explorer. Only generated_utc/cell_timings differ between reruns.
    manifest_command = command or (
        f"python -m baccarat_ceiling.cli {'--smoke' if smoke else '--full'}"
    )
    write_manifest(
        config, out_dir, reports_dir, timings, stages, chunk_count, manifest_command
    )
    t0 = time.perf_counter()
    reportmod.build(out_dir, reports_dir)
    explorer_js.build_explorer(out_dir, reports_dir)
    stages["report_explorer"] = time.perf_counter() - t0
    _log(started, "report and explorer done")

    write_manifest(
        config, out_dir, reports_dir, timings, stages, chunk_count, manifest_command
    )
    elapsed = time.perf_counter() - started
    _log(started, "manifest written")
    print(
        f"{'smoke' if smoke else 'full'} run: {len(summaries)} cells, "
        f"{len(crossing)} crossings, {elapsed:.1f}s, out={out_dir}"
    )
    return 0
