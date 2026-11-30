"""Static, self-contained HTML report generated from committed summaries."""

from __future__ import annotations

import csv
import html
import json
import os
from pathlib import Path

from . import figures as figmod
from .paths import detect_root

FIGURES = [
    ("fig1_validation.png", "Validation gate", "Engine vs published full-shoe EV (left, 1:1) and 8-deck removal effects (right). Residuals are in units of 1e-7; all 30 are inside ±1."),
    ("fig2_ceiling_curve.png", "Weighted edge by depth", "Weighted Q(0.99) with 95% intervals, and Q(0.50), against achieved penetration. 1 deck is exact at four depths; d≥2 are samples at M = 100,000 draws per cell and carry 95% bootstrap bands. Units: profit per unit staked."),
    ("fig3_edge_distribution.png", "The whole reachable distribution", "Weighted CCDF of BEST at each reported one-deck depth (n = 286,550, 1,868,755, 286,550 and 4,915 compositions; exact). Units: profit per unit staked. The orange point is Q(0.99). This is the static fallback for the explorer."),
    ("fig4_crossing.png", "Crossing depths", "Smallest penetration with a positive weighted Q(0.99); n is the number of cards removed at the crossing. Units: penetration fraction. The dashed oracle line uses the support maximum and is a labelled lower bound for d≥2."),
    ("fig5_betting.png", "Betting systems: distribution, not mean", "Terminal-bankroll ECDF over simulated sessions for four arms (100 sessions for the fixed-stake arms, 10 for the exact-composition arm; 1,000,000 and 100,000 hands). Mean EV is unchanged by the proposition; variance and ruin are not."),
    ("fig6_kelly.png", "Growth collapses under estimation error", "Fraction of Kelly growth retained when the win probability is misestimated by ε, for a Banker bet (b=0.95), on a deterministic edge-by-ε grid. The loss is second order in ε."),
    ("fig7_count_vs_oracle.png", "Oracle vs linear count", "Weighted positive fraction of the exact-composition oracle (better of B/P) with 95% Wilson intervals, at 8 decks/90% (n = 374 removed, M = 100,000 draws), against the published Banker-only linear-count frequency. Different instruments; the ratio is descriptive."),
]


def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _f(value, digits=4) -> str:
    try:
        x = float(value)
    except (TypeError, ValueError):
        return html.escape(str(value))
    if x != x:
        return "—"
    return f"{x:+.{digits}f}"


def _pct(value, digits=2) -> str:
    try:
        x = 100.0 * float(value)
    except (TypeError, ValueError):
        return "—"
    if x != x:
        return "—"
    return f"{x:+.{digits}f}%"


def _table(headers, rows) -> str:
    out = ["<table><thead><tr>"]
    out.extend(f"<th>{html.escape(h)}</th>" for h in headers)
    out.append("</tr></thead><tbody>")
    for row in rows:
        out.append("<tr>")
        out.extend(f"<td>{c}</td>" for c in row)
        out.append("</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def _fig(figures_dir: Path, reports_dir: Path, name: str, title: str, caption: str) -> str:
    path = figures_dir / name
    if not path.exists():
        return ""
    href = html.escape(os.path.relpath(path, reports_dir))
    return (
        f"<figure><img src='{href}' alt='{html.escape(title)}'>"
        f"<figcaption><strong>{html.escape(title)}.</strong> {html.escape(caption)}</figcaption></figure>"
    )


def build(out_dir: Path, reports_dir: Path) -> Path:
    summaries = out_dir / "summaries"
    figures_dir = out_dir / "figures"
    manifest = {}
    if (out_dir / "manifest.json").exists():
        manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    smoke = bool(manifest.get("smoke", "smoke" in str(out_dir)))

    gate = _read(summaries / "validation_gate.csv")
    full = _read(summaries / "full_shoe_ev.csv")
    cells = _read(summaries / "ceiling_cells.csv")
    ties = _read(summaries / "tie_cells.csv")
    crossing = _read(summaries / "crossing.csv")
    counts = _read(summaries / "count_comparison.csv")
    betting = _read(summaries / "betting_sim.csv")
    kelly = _read(summaries / "kelly.csv")
    robust = _read(summaries / "robustness.csv")

    gate_pass = sum(1 for r in gate if r.get("pass") in ("true", "True", "1"))
    parts = []
    parts.append("<!doctype html><html lang='en'><head><meta charset='utf-8'>")
    parts.append("<meta name='viewport' content='width=device-width, initial-scale=1'>")
    parts.append("<title>Baccarat counting ceiling — results</title>")
    parts.append(
        "<style>body{font:15px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;"
        "max-width:1080px;margin:0 auto;padding:2rem 1.2rem 4rem;color:#1a1a1a}"
        "h1{font-size:1.55rem;margin:0 0 .3rem}h2{font-size:1.15rem;margin:2rem 0 .5rem}"
        "p{max-width:78ch}table{border-collapse:collapse;width:100%;font-size:.78rem;margin:.6rem 0 1.2rem}"
        "th,td{border-bottom:1px solid #e5e5e5;padding:.28rem .35rem;text-align:right}"
        "th{background:#fafafa}td:first-child,th:first-child{text-align:left}"
        "figure{margin:1.2rem 0}img{max-width:100%;height:auto;border:1px solid #ddd;border-radius:6px}"
        "figcaption{font-size:.8rem;color:#444;max-width:80ch;margin-top:.35rem}"
        ".banner{border:1px solid #b3261e;background:#fff6f5;padding:.8rem 1rem;border-radius:8px;margin:1rem 0}"
        ".note{color:#555;font-size:.85rem}a{color:#0072B2}"
        ".ok{color:#00796b;font-weight:600}.bad{color:#b3261e;font-weight:600}</style></head><body>"
    )
    parts.append("<h1>Baccarat counting ceiling</h1>")
    parts.append(
        "<p class='note'>What edge can exact knowledge of the remaining shoe composition give in "
        "punto banco, as a function of deck count and penetration? The weighted distribution is the "
        "primary object; the support maximum is reported only with the probability of the state that "
        "attains it.</p>"
    )
    if smoke:
        parts.append(
            "<div class='banner'><strong>SMOKE RUN.</strong> Reduced sample sizes, a grid-resolution "
            "crossing search, and a reduced robustness rerun. Every number here is produced by the "
            "committed code, but this is not the campaign and must not be quoted as a final result. "
            "The campaign writes <code>artifacts/</code> with the full design.</div>"
        )
    parts.append(
        f"<p>Validation gate: <span class='{'ok' if gate_pass == len(gate) and gate else 'bad'}'>"
        f"{gate_pass}/{len(gate)} rows pass</span>. "
        f"Master seed <code>{manifest.get('master_seed', '—')}</code>; config digest "
        f"<code>{str(manifest.get('config_digest', '—'))[:16]}…</code>.</p>"
    )

    parts.append("<h2>Headline cells</h2>")
    key_cells = [
        r for r in cells if (r["deck"] == "1" and r["n_removed"] == "46") or
        (r["deck"] == "8" and r["n_removed"] == "374")
    ]
    parts.append(
        _table(
            ["deck", "penetration", "method", "n", "Q(0.99) [95%]", "π [95%]", "atom", "max (weight)"],
            [
                [
                    r["deck"],
                    f"{100 * float(r['penetration_achieved']):.2f}%",
                    r["method"],
                    r["n_removed"],
                    f"{_f(r['p99'])} [{_f(r['p99_lo'])}, {_f(r['p99_hi'])}]",
                    f"{_pct(r['pi_positive'])} [{_pct(r['pi_lo'])}, {_pct(r['pi_hi'])}]",
                    _pct(r["atom_zero"]),
                    f"{_f(r['max_best'])} ({float(r['max_best_weight']):.2e})",
                ]
                for r in key_cells
            ],
        )
    )
    parts.append(
        "<p class='note'>π is the weighted fraction with BEST &gt; 0 at one bet opportunity per "
        "composition; the atom is the fraction at exactly zero. The maximum is an oracle bound and is "
        "reported only with the weight of the state that attains it.</p>"
    )

    parts.append("<h2>Validation</h2>")
    parts.append(
        f"<p>{len(gate)} rows: 15 full-shoe EVs at 1e-9, 30 removal effects at 1e-7 units. "
        f"Outcome integers and the EV inversion are checked by the gate tests.</p>"
    )
    parts.append(
        _table(
            ["deck", "E_banker", "E_player", "E_tie", "P_banker", "P_player", "P_tie"],
            [
                [
                    r["deck"],
                    _f(r["ev_banker"], 9),
                    _f(r["ev_player"], 9),
                    _f(r["ev_tie"], 9),
                    _f(r["p_banker"], 6),
                    _f(r["p_player"], 6),
                    _f(r["p_tie"], 6),
                ]
                for r in full
            ],
        )
    )

    parts.append("<h2>Ceiling cells</h2>")
    parts.append(
        _table(
            ["deck", "nominal p", "achieved p", "n", "method", "coverage", "Q(0.50)", "Q(0.90)", "Q(0.99) [95%]", "π", "atom", "max (weight)"],
            [
                [
                    r["deck"],
                    f"{100 * float(r['penetration_nominal']):.1f}%",
                    f"{100 * float(r['penetration_achieved']):.2f}%",
                    r["n_removed"],
                    r["method"],
                    r["coverage"],
                    _pct(r["p50"]),
                    _pct(r["p90"]),
                    f"{_pct(r['p99'])} [{_pct(r['p99_lo'])}, {_pct(r['p99_hi'])}]",
                    _pct(r["pi_positive"]),
                    _pct(r["atom_zero"]),
                    f"{_pct(r['max_best'])} ({float(r['max_best_weight']):.2e})",
                ]
                for r in cells
            ],
        )
    )

    parts.append("<h2>Tie bet</h2>")
    parts.append(
        _table(
            ["deck", "achieved p", "n", "method", "mean", "Q(0.99)", "π(tie) [95%]", "max (weight)", "max bound", "all-zero stub E", "stub weight"],
            [
                [
                    r["deck"],
                    f"{100 * float(r['penetration_achieved']):.2f}%",
                    r["n_removed"],
                    r["method"],
                    _pct(r["mean_tie"]),
                    _pct(r["p99"]),
                    f"{_pct(r['pi_tie_positive'])} [{_pct(r['pi_tie_lo'])}, {_pct(r['pi_tie_hi'])}]",
                    f"{_pct(r['max_tie'])} ({float(r['max_tie_weight']):.2e})",
                    r.get("max_tie_bound", ""),
                    _f(r["degenerate_stub_E"], 3),
                    f"{float(r['degenerate_stub_weight']):.2e}",
                ]
                for r in ties
            ],
        )
    )
    parts.append(
        "<p class='note'>The all-zero stub is a certain tie (E_t = 8, BEST = 0). It is named here and "
        "excluded from the headline. Every tie sentence needs penetration, the weight of the best "
        "state, the weighted positive fraction, and the e/9 estimation-error condition.</p>"
    )

    parts.append("<h2>Crossing depths</h2>")
    parts.append(
        _table(
            ["deck", "quantile", "p*", "bracket", "n*", "method", "exists"],
            [
                [
                    r["deck"],
                    r["q"],
                    f"{100 * float(r['p_star']):.2f}%" if r["exists"] in ("true", "True", "1") else "—",
                    f"[{100 * float(r['p_star_lo']):.2f}%, {100 * float(r['p_star_hi']):.2f}%]"
                    if r["exists"] in ("true", "True", "1") else "—",
                    r["n_star"],
                    r["method"],
                    r["exists"],
                ]
                for r in crossing
            ],
        )
    )

    parts.append("<h2>Count comparison</h2>")
    parts.append(
        _table(
            ["deck", "penetration", "oracle π [95%]", "linear count", "ratio", "note"],
            [
                [
                    r["deck"],
                    f"{100 * float(r['penetration']):.2f}%",
                    f"{_pct(r['oracle_pi_positive'])} [{_pct(r['oracle_lo'])}, {_pct(r['oracle_hi'])}]",
                    _pct(r["linear_count_pi"], 4),
                    f"{float(r['ratio']):.1f}×",
                    html.escape(r["instrument_note"]),
                ]
                for r in counts
            ],
        )
    )

    parts.append("<h2>Betting illustration</h2>")
    parts.append(
        _table(
            ["strategy", "trials", "hands", "mean EV/unit", "terminal mean", "5–95%", "H_ruin", "total staked", "cap binds at"],
            [
                [
                    r["strategy"].replace("_", " "),
                    r["trials"],
                    r["hands"],
                    _pct(r["mean_ev"]),
                    f"{float(r['terminal_mean']):.1f}",
                    f"{float(r['terminal_p05']):.1f}–{float(r['terminal_p95']):.1f}",
                    _pct(r["H_ruin"]),
                    f"{float(r['total_staked']):.0f}",
                    r["stake_cap_binds_at"],
                ]
                for r in betting
            ],
        )
    )

    parts.append("<h2>Kelly</h2>")
    parts.append(
        _table(
            ["edge", "payoff", "f*", "G(f*)", "ε", "G with error", "ε doubling f*"],
            [
                [
                    _pct(r["edge"], 2),
                    _f(r["payoff"], 2),
                    _f(r["f_star"], 5),
                    f"{float(r['G_f_star']):.3e}",
                    _f(r["eps"], 4),
                    f"{float(r['G_with_error']):.3e}",
                    _f(r["eps_zero_growth"], 4),
                ]
                for r in kelly
            ],
        )
    )

    if robust:
        parts.append("<h2>Robustness</h2>")
        parts.append(
            _table(
                ["check", "metric", "cell", "value", "reference", "agrees"],
                [[r["check"], r["metric"], r["cell"], r["value"], r["reference"], r["agrees"]] for r in robust],
            )
        )

    parts.append("<h2>Figures</h2>")
    for name, title, caption in FIGURES:
        parts.append(_fig(figures_dir, reports_dir, name, title, caption))

    parts.append("<h2>Reproduce</h2>")
    parts.append(
        "<p><code>make setup &amp;&amp; make test</code>; <code>make smoke</code> writes "
        "<code>artifacts/smoke/</code>; <code>make full</code> runs the campaign (not CI); "
        "<code>make verify</code> recomputes the headline from committed summaries. "
        "The interactive shoe-state explorer is <a href='explorer.html'>explorer.html</a>; "
        "its static fallback is fig3.</p>"
    )
    if manifest:
        parts.append(
            f"<p class='note'>Manifest: config digest <code>{manifest.get('config_digest', '—')}</code>, "
            f"prereg <code>{str(manifest.get('prereg_sha', '—'))[:12]}</code>, "
            f"python {manifest.get('python_version', '—')}, numpy {manifest.get('numpy_version', '—')}.</p>"
        )
    parts.append(
        "<h2>Limitations</h2><p class='note'>The one-deck exact claim covers four named depths, not "
        "every penetration. For d≥2 the maximum is a sample-max lower bound. The oracle assumes "
        "error-free exact composition knowledge and optimal selection; execution error, table limits, "
        "and the opportunity cost of tracking are outside the model. The tie's positive tail is a "
        "last-hand phenomenon, not a freely actionable strategy.</p>"
    )
    parts.append("</body></html>")

    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / "index.html"
    path.write_text("\n".join(parts), encoding="utf-8")
    return path


def rebuild() -> int:
    out_dir, reports_dir = detect_root()
    figmod.build_all(out_dir)
    build(out_dir, reports_dir)
    print(f"rebuild: figures in {out_dir / 'figures'}, report in {reports_dir / 'index.html'}")
    return 0
