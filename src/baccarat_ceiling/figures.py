"""Publication figures, generated only from committed summaries.

Okabe-Ito colours, 300 dpi, thin spines, no grid, no 3-D, no dual axes. Every
figure has one message; the caption (in the report) states n, units, and what
the band means.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

OK = {
    "banker": "#0072B2",
    "player": "#D55E00",
    "tie": "#009E73",
    "orange": "#E69F00",
    "sky": "#56B4E9",
    "purple": "#CC79A7",
    "grey": "#666666",
    "black": "#000000",
}


def _style() -> None:
    plt.rcParams.update(
        {
            "font.size": 8,
            "axes.titlesize": 8,
            "axes.labelsize": 8,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "legend.fontsize": 7,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": False,
            "figure.dpi": 300,
            "savefig.dpi": 300,
        }
    )


def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _save(fig, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=300, metadata={"Software": None}, bbox_inches="tight")
    plt.close(fig)
    return path


def fig1_validation(summaries: Path, figures: Path):
    rows = _read(summaries / "validation_gate.csv")
    full = [r for r in rows if r["source"] == "woo_1to12"]
    removal = [r for r in rows if r["source"] == "appendix2_effect_x1e7"]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0))
    colors = {"banker": OK["banker"], "player": OK["player"], "tie": OK["tie"]}
    for bet, color in colors.items():
        pts = [(float(r["published_ev"]), float(r["engine_ev"])) for r in full if r["bet"] == bet]
        if pts:
            xs, ys = zip(*pts)
            axes[0].scatter(xs, ys, s=18, color=color, label=bet, zorder=3)
    vals = [float(r["published_ev"]) for r in full] + [float(r["engine_ev"]) for r in full]
    if vals:
        lo, hi = min(vals), max(vals)
        axes[0].plot([lo, hi], [lo, hi], color=OK["grey"], lw=0.8, zorder=1)
    axes[0].set_xlabel("published full-shoe EV (per unit)")
    axes[0].set_ylabel("engine EV (per unit)")
    axes[0].set_title("Full-shoe gate: 15 values, 1e-9")
    axes[0].legend(frameon=False, loc="upper left")

    axes[1].axhline(0.0, color=OK["grey"], lw=0.8)
    for bet, color in colors.items():
        pts = [r for r in removal if r["bet"] == bet]
        if not pts:
            continue
        axes[1].plot(
            range(len(pts)),
            [float(r["engine_ev"]) - float(r["published_ev"]) for r in pts],
            marker="o",
            ms=2.5,
            lw=0.8,
            color=color,
            label=bet,
        )
    axes[1].axhline(1.0, color=OK["grey"], lw=0.5, ls=":")
    axes[1].axhline(-1.0, color=OK["grey"], lw=0.5, ls=":")
    axes[1].set_ylim(-1.2, 1.2)
    axes[1].set_xlabel("removed card value (0 = ten/J/Q/K)")
    axes[1].set_ylabel("engine − published (1e-7)")
    axes[1].set_title("Removal effects: all inside ±1 unit")
    axes[1].legend(frameon=False, loc="upper right")
    fig.tight_layout()
    return _save(fig, figures / "fig1_validation.png")


def fig2_ceiling_curve(summaries: Path, figures: Path):
    rows = _read(summaries / "ceiling_curve.csv")
    decks = sorted({int(r["deck"]) for r in rows})
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.2), sharex=True, sharey=True)
    flat = axes.ravel()
    for ax, deck in zip(flat, decks):
        pts = sorted([r for r in rows if int(r["deck"]) == deck], key=lambda r: float(r["penetration_achieved"]))
        x = [float(r["penetration_achieved"]) for r in pts]
        y = [float(r["Q_p99"]) for r in pts]
        lo = [float(r["Q_p99_lo"]) for r in pts]
        hi = [float(r["Q_p99_hi"]) for r in pts]
        ax.fill_between(x, lo, hi, color=OK["banker"], alpha=0.18, lw=0)
        ax.plot(x, y, color=OK["banker"], marker="o", ms=2.5, lw=1.0, label="Q(0.99)")
        ax.plot(
            x,
            [float(r["Q_p50"]) for r in pts],
            color=OK["player"],
            ls="--",
            lw=0.8,
            label="Q(0.50)",
        )
        ax.axhline(0.0, color=OK["grey"], lw=0.8)
        ax.set_title(f"{deck} deck{'s' if deck > 1 else ''}")
        if x:
            pi = float(pts[-1]["pi_positive"])
            ax.annotate(
                f"π={100 * pi:.1f}%",
                xy=(x[-1], y[-1]),
                xytext=(-4, 4),
                textcoords="offset points",
                fontsize=6.5,
                ha="right",
            )
    for ax in flat[len(decks):]:
        ax.set_visible(False)
    for ax in axes[-1]:
        ax.set_xlabel("achieved penetration")
    for ax in axes[:, 0]:
        ax.set_ylabel("weighted quantile (profit/unit)")
    flat[0].set_ylim(-0.06, 0.14)
    flat[0].legend(frameon=False, loc="upper left")
    fig.tight_layout()
    return _save(fig, figures / "fig2_ceiling_curve.png")


def fig3_edge_distribution(summaries: Path, figures: Path):
    rows = _read(summaries / "quantiles_1deck.csv")
    depths = sorted({int(r["n_removed"]) for r in rows if int(r["n_removed"]) > 0})
    if not depths:
        depths = sorted({int(r["n_removed"]) for r in rows})
    fig, axes = plt.subplots(1, max(1, len(depths)), figsize=(2.2 * max(1, len(depths)), 2.6), sharey=True)
    if len(depths) == 1:
        axes = [axes]
    for ax, n in zip(axes, depths):
        pts = sorted([r for r in rows if int(r["n_removed"]) == n], key=lambda r: float(r["q"]))
        x = [float(r["quantile"]) for r in pts]
        y = [1.0 - float(r["q"]) for r in pts]
        ax.plot(x, y, color=OK["banker"], lw=1.0)
        ax.axvline(0.0, color=OK["grey"], lw=0.8)
        near = min(pts, key=lambda r: abs(float(r["q"]) - 0.99)) if pts else None
        if near is not None:
            ax.scatter(
                [float(near["quantile"])],
                [1.0 - float(near["q"])],
                color=OK["orange"],
                s=16,
                zorder=3,
                label="Q(0.99)",
            )
        p = float(pts[0]["penetration_achieved"]) if pts else 0.0
        ax.set_title(f"n={n} ({100 * p:.1f}%)")
        ax.set_xlabel("edge BEST (profit/unit)")
    axes[0].set_ylabel("weighted CCDF  P(BEST > x)")
    axes[0].legend(frameon=False, loc="upper right")
    fig.tight_layout()
    return _save(fig, figures / "fig3_edge_distribution.png")


def fig4_crossing(summaries: Path, figures: Path):
    rows = _read(summaries / "crossing.csv")
    fig, ax = plt.subplots(figsize=(4.4, 2.9))
    series = [
        ("0.5", OK["player"], "-", "p*(0.50)"),
        ("0.99", OK["banker"], "-", "p*(0.99)"),
        ("K", OK["tie"], "--", "oracle crossing p*(K)"),
    ]
    for q, color, ls, label in series:
        pts = [r for r in rows if r["q"] == q and r["exists"] in ("true", "True", "1")]
        if not pts:
            continue
        pts.sort(key=lambda r: int(r["deck"]))
        x = [int(r["deck"]) for r in pts]
        y = [float(r["p_star"]) for r in pts]
        lo = [float(r["p_star_lo"]) for r in pts]
        hi = [float(r["p_star_hi"]) for r in pts]
        ax.errorbar(
            x,
            y,
            yerr=[[max(0.0, yi - li) for yi, li in zip(y, lo)], [max(0.0, hi_i - yi) for yi, hi_i in zip(y, hi)]],
            color=color,
            ls=ls,
            marker="o",
            ms=3,
            lw=1.0,
            capsize=2,
            label=label,
        )
    ax.axhline(0.75, color=OK["grey"], lw=0.6, ls=":")
    ax.axhline(0.90, color=OK["grey"], lw=0.6, ls=":")
    ax.set_xticks([1, 2, 4, 6, 8])
    ax.set_xlabel("decks")
    ax.set_ylabel("crossing penetration p*")
    ax.set_ylim(0.0, 1.0)
    ax.legend(frameon=False, loc="best")
    missing = [r for r in rows if r["q"] == "0.99" and r["exists"] not in ("true", "True", "1")]
    if missing:
        ax.annotate(
            "no crossing ≤ 90%: " + ", ".join(f"{r['deck']}d" for r in missing),
            xy=(0.02, 0.98),
            xycoords="axes fraction",
            va="top",
            fontsize=6.5,
            color=OK["grey"],
        )
    fig.tight_layout()
    return _save(fig, figures / "fig4_crossing.png")


def fig5_betting(summaries: Path, figures: Path):
    ecdf_rows = _read(summaries / "betting_terminal_ecdf.csv")
    sim_rows = _read(summaries / "betting_sim.csv")
    fig, ax = plt.subplots(figsize=(4.6, 3.0))
    colors = {
        "flat_banker": OK["banker"],
        "martingale_banker": OK["player"],
        "proportional": OK["tie"],
        "oracle_half_kelly": OK["purple"],
    }
    for strategy, color in colors.items():
        pts = sorted([r for r in ecdf_rows if r["strategy"] == strategy], key=lambda r: float(r["bankroll"]))
        if not pts:
            continue
        x = [float(r["bankroll"]) for r in pts]
        y = [float(r["ecdf"]) for r in pts]
        ax.step(x, y, where="post", color=color, lw=1.0, label=strategy.replace("_", " "))
    ax.axvline(1000.0, color=OK["grey"], ls=":", lw=0.7)
    ax.set_xlabel("terminal bankroll after the session (units)")
    ax.set_ylabel("ECDF over sessions")
    ax.legend(frameon=False, loc="upper left")
    if sim_rows:
        note = "; ".join(
            f"{r['strategy'].replace('_', ' ')}: ruin {100 * float(r['H_ruin']):.1f}%"
            for r in sim_rows
        )
        ax.annotate(note, xy=(0.02, 0.02), xycoords="axes fraction", fontsize=6, color=OK["grey"])
    fig.tight_layout()
    return _save(fig, figures / "fig5_betting.png")


def fig6_kelly(summaries: Path, figures: Path):
    rows = _read(summaries / "kelly.csv")
    fig, ax = plt.subplots(figsize=(4.4, 2.9))
    bank = [r for r in rows if abs(float(r["payoff"]) - 0.95) < 1e-12]
    edges = sorted({float(r["edge"]) for r in bank})
    palette = [OK["banker"], OK["player"], OK["tie"], OK["orange"], OK["purple"]]
    for edge, color in zip(edges, palette):
        pts = sorted([r for r in bank if abs(float(r["edge"]) - edge) < 1e-15], key=lambda r: float(r["eps"]))
        if not pts:
            continue
        g_star = float(pts[0]["G_f_star"])
        if g_star == 0:
            continue
        x = [float(r["eps"]) for r in pts]
        y = [float(r["G_with_error"]) / g_star for r in pts]
        ax.plot(x, y, marker="o", ms=3, lw=0.9, color=color, label=f"edge {100 * edge:.1f}%")
    ax.axhline(0.0, color=OK["grey"], lw=0.7)
    ax.set_xscale("log")
    ax.set_xlabel("estimation error ε (probability)")
    ax.set_ylabel("growth retained  G(f̂) / G(f*)")
    ax.legend(frameon=False, loc="lower left")
    fig.tight_layout()
    return _save(fig, figures / "fig6_kelly.png")


def fig7_count_vs_oracle(summaries: Path, figures: Path):
    rows = _read(summaries / "count_comparison.csv")
    row = next((r for r in rows if int(r["deck"]) == 8), rows[0] if rows else None)
    fig, ax = plt.subplots(figsize=(4.4, 3.0))
    if row is None:
        ax.text(0.5, 0.5, "no count comparison rows", ha="center", va="center")
    else:
        oracle = float(row["oracle_pi_positive"])
        lo, hi = float(row["oracle_lo"]), float(row["oracle_hi"])
        linear = float(row["linear_count_pi"])
        floor = 1e-6
        ax.bar([0, 1], [max(oracle, floor), max(linear, floor)], color=[OK["banker"], OK["orange"]], width=0.6)
        ax.errorbar([0], [max(oracle, floor)], yerr=[[max(oracle, floor) - max(lo, floor)], [max(hi, floor) - max(oracle, floor)]],
                    color=OK["black"], capsize=3, lw=0.8)
        ax.set_yscale("log")
        ax.set_xticks([0, 1], ["exact composition\nbetter of B/P", "published linear count\nBanker only"])
        ax.set_ylabel("fraction of bet opportunities\nwith positive EV")
        ratio = oracle / linear if linear > 0 else float("inf")
        ax.annotate(
            f"≈{ratio:.0f}×; different instruments,\nnot a refutation",
            xy=(0.5, 0.92),
            xycoords="axes fraction",
            ha="center",
            fontsize=6.5,
        )
        ax.annotate(f"{100 * oracle:.2f}%", xy=(0, max(oracle, floor)), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=6.5)
        ax.annotate(f"{100 * linear:.4f}%", xy=(1, max(linear, floor)), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=6.5)
    fig.tight_layout()
    return _save(fig, figures / "fig7_count_vs_oracle.png")


def build_all(out_dir: Path) -> list[Path]:
    _style()
    summaries = out_dir / "summaries"
    figures = out_dir / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    paths = [
        fig1_validation(summaries, figures),
        fig2_ceiling_curve(summaries, figures),
        fig3_edge_distribution(summaries, figures),
        fig4_crossing(summaries, figures),
        fig5_betting(summaries, figures),
        fig6_kelly(summaries, figures),
        fig7_count_vs_oracle(summaries, figures),
    ]
    return paths
