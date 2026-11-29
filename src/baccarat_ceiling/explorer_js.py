"""Build the single-file shoe-state explorer and its 200 Python fixtures.

The interactive page exists because the state space is the finding: no static
figure can show that removing one card of a given value moves the Banker edge by
a different amount. The page embeds an exact DP in plain JavaScript, validates
it against 200 Python-generated fixtures, and falls back to a static table and
the committed fig3 when JavaScript is unavailable.
"""

from __future__ import annotations

import csv
import html
import json
import math
import os
from pathlib import Path

import numpy as np

from .composition import caps, full_shoe
from .ev import ev_batch
from .paths import detect_root
from .sampling import sample_compositions

ENGINE_PATH = Path(__file__).with_name("explorer_engine.js")


def _fixed_compositions() -> list[np.ndarray]:
    fixed = [
        full_shoe(1),
        full_shoe(2),
        full_shoe(4),
        full_shoe(6),
        full_shoe(8),
        np.array([6, 0, 0, 0, 0, 0, 0, 0, 0, 0], dtype=np.int64),
        np.array([0, 0, 0, 3, 3, 0, 0, 0, 0, 0], dtype=np.int64),
        np.array([0, 0, 0, 0, 0, 0, 0, 3, 3, 0], dtype=np.int64),
        np.array([0, 0, 4, 2, 0, 0, 0, 0, 0, 0], dtype=np.int64),
        np.array([0, 0, 0, 0, 0, 0, 0, 0, 0, 6], dtype=np.int64),
    ]
    for value in range(10):
        comp = full_shoe(8)
        comp[value] -= 1
        fixed.append(comp)
    return fixed


def fixtures() -> list[dict]:
    """Return 200 deterministic ``{counts, ev}`` fixtures with Python EVs."""
    rng = np.random.default_rng(20261129)
    comps: list[np.ndarray] = list(_fixed_compositions())
    while len(comps) < 200:
        decks = int(rng.choice([1, 2, 4, 6, 8]))
        n_removed = int(rng.integers(0, 52 * decks - 5))
        comps.append(sample_compositions(decks, n_removed, 1, rng)[0])
    comps = comps[:200]

    groups: dict[int, list[int]] = {}
    for i, comp in enumerate(comps):
        groups.setdefault(int(comp.sum()), []).append(i)
    evs = np.zeros((len(comps), 3), dtype=np.float64)
    for total, indices in groups.items():
        block = np.stack([comps[i] for i in indices])
        evs[indices] = ev_batch(block, total)

    return [
        {"counts": [int(x) for x in comp], "ev": [float(x) for x in evs[i]]}
        for i, comp in enumerate(comps)
    ]


def _read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _q99_rows(summaries: Path) -> list[dict]:
    rows = []
    for row in _read_csv(summaries / "ceiling_curve.csv"):
        rows.append(
            {
                "deck": int(row["deck"]),
                "n": int(row["n_removed"]),
                "p": float(row["penetration_achieved"]),
                "q99": float(row["Q_p99"]),
                "pi": float(row["pi_positive"]),
                "atom": float(row["atom_zero"]),
            }
        )
    return rows


def _fixture_table(fx: list[dict]) -> str:
    lines = [
        "<table id='fixtures' class='fixtures'>",
        "<thead><tr><th>#</th><th>counts (0..9)</th><th>Python E<sub>b</sub></th>"
        "<th>Python E<sub>p</sub></th><th>Python E<sub>t</sub></th>"
        "<th>JS E<sub>b</sub></th><th>JS E<sub>p</sub></th><th>JS E<sub>t</sub></th>"
        "<th>max |err|</th></tr></thead><tbody>",
    ]
    for i, row in enumerate(fx):
        counts = " ".join(str(x) for x in row["counts"])
        ev = row["ev"]
        lines.append(
            f"<tr><td>{i + 1}</td><td class='counts'>{counts}</td>"
            f"<td>{ev[0]:.12g}</td><td>{ev[1]:.12g}</td><td>{ev[2]:.12g}</td>"
            f"<td class='jsb' data-i='{i}'>—</td><td class='jsp' data-i='{i}'>—</td>"
            f"<td class='jst' data-i='{i}'>—</td><td class='err' data-i='{i}'>—</td></tr>"
        )
    lines.append("</tbody></table>")
    return "\n".join(lines)


def build_explorer(out_dir: Path, reports_dir: Path) -> Path:
    """Write ``explorer.html`` with inline engine, fixtures, data, and fallback."""
    summaries = out_dir / "summaries"
    figures = out_dir / "figures"
    fig3 = figures / "fig3_edge_distribution.png"
    fig3_href = os.path.relpath(fig3, reports_dir)
    engine = ENGINE_PATH.read_text(encoding="utf-8")
    fx = fixtures()
    q99 = _q99_rows(summaries)
    table = _fixture_table(fx)
    fixtures_json = json.dumps(fx, separators=(",", ":"))
    q99_json = json.dumps(q99, separators=(",", ":"))

    deck_options = "".join(f"<option value='{d}'>{d}</option>" for d in range(1, 9))
    count_inputs = "".join(
        f"<label>c{v}<input type='number' id='c{v}' min='0' step='1' value='0'></label>"
        for v in range(10)
    )
    remove_buttons = "".join(
        f"<button type='button' class='rm' data-v='{v}' aria-label='Remove one card of value {v}'>−{v}</button>"
        for v in range(10)
    )

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Shoe-state explorer — baccarat composition edge</title>
<style>
:root {{ color-scheme: light; }}
body {{ font: 15px/1.5 system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
       margin: 0 auto; max-width: 1180px; padding: 2rem 1.25rem 4rem; color: #1a1a1a; }}
h1 {{ font-size: 1.5rem; margin: 0 0 .25rem; }}
h2 {{ font-size: 1.1rem; margin: 2rem 0 .5rem; }}
p.note {{ color: #555; max-width: 70ch; }}
.panel {{ border: 1px solid #ddd; border-radius: 8px; padding: 1rem; margin: 1rem 0; }}
label {{ display: inline-block; margin: .25rem .5rem .25rem 0; font-size: .9rem; color: #333; }}
input[type=number] {{ width: 4.2rem; margin-left: .3rem; padding: .2rem .3rem;
       border: 1px solid #bbb; border-radius: 4px; font: inherit; }}
select {{ padding: .25rem; font: inherit; }}
button {{ padding: .35rem .7rem; margin: .2rem .3rem .2rem 0; border: 1px solid #888;
          border-radius: 5px; background: #f7f7f7; font: inherit; cursor: pointer; }}
button:hover {{ background: #eee; }}
button:focus, input:focus, select:focus {{ outline: 2px solid #0072B2; outline-offset: 1px; }}
.out {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: .6rem; }}
.out div {{ background: #f7f7f7; border-radius: 6px; padding: .5rem .6rem; }}
.out b {{ display: block; font-size: .78rem; color: #555; font-weight: 600;
          text-transform: uppercase; letter-spacing: .03em; }}
.out span {{ font-variant-numeric: tabular-nums; font-size: 1.05rem; }}
table {{ border-collapse: collapse; width: 100%; font-size: .78rem; }}
th, td {{ border-bottom: 1px solid #e5e5e5; padding: .25rem .3rem; text-align: right; }}
th {{ position: sticky; top: 0; background: #fff; }}
td.counts {{ text-align: left; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
tbody tr:nth-child(even) {{ background: #fafafa; }}
.scroll {{ max-height: 22rem; overflow: auto; border: 1px solid #ddd; border-radius: 6px; }}
.status {{ font-weight: 600; }}
.status.ok {{ color: #00796b; }}
.status.bad {{ color: #b3261e; }}
.noscript {{ border: 1px solid #b3261e; background: #fff6f5; padding: 1rem; border-radius: 8px; }}
img {{ max-width: 100%; height: auto; border: 1px solid #ddd; border-radius: 6px; }}
</style>
</head>
<body>
<h1>Shoe-state explorer</h1>
<p class="note">Exact conditional expected value of one punto-banco hand from a known
composition. This page is an illustration of the exact engine, not betting advice.
The state space is the finding: removing one card of value <em>v</em> moves Banker,
Player, and Tie by different amounts, and the effect depends on the rest of the shoe.</p>
<p id="selftest" class="status" aria-live="polite">Running the 200-fixture self-test…</p>

<div class="panel">
  <h2>Choose a state</h2>
  <label>decks <select id="decks">{deck_options}</select></label>
  <p>{count_inputs}</p>
  <p>{remove_buttons}</p>
  <p>
    <button type="button" id="recompute">Recompute</button>
    <button type="button" id="reset">Reset to full shoe</button>
    <button type="button" id="zero">All values zero</button>
  </p>
  <div class="out" aria-live="polite">
    <div><b>E<sub>b</sub> (Banker)</b><span id="eb">—</span></div>
    <div><b>E<sub>p</sub> (Player)</b><span id="ep">—</span></div>
    <div><b>E<sub>t</sub> (Tie)</b><span id="et">—</span></div>
    <div><b>BEST</b><span id="best">—</span></div>
    <div><b>House edge (better side)</b><span id="edge">—</span></div>
    <div><b>Q(0.99) nearest depth</b><span id="q99">—</span></div>
    <div><b>Kelly fraction (better side)</b><span id="kelly">—</span></div>
    <div><b>Half-Kelly stake at 1000</b><span id="stake">—</span></div>
  </div>
  <p class="note" id="depthnote"></p>
</div>

<h2>Why this page</h2>
<p class="note">The exact composition edge is a ten-dimensional object. A linear count
projects it onto one dimension; the difference is the object-mismatch discussion in
the report. The static figure <a href="{html.escape(fig3_href)}">fig3_edge_distribution.png</a>
shows the weighted distribution and is the fallback if JavaScript is disabled.</p>

<noscript>
  <div class="noscript">
    <p><strong>JavaScript is disabled.</strong> The interactive recomputation is
    unavailable, but the 200 validation fixtures below are rendered as static HTML and
    the committed static fallback figure is linked here:
    <a href="{html.escape(fig3_href)}">fig3_edge_distribution.png</a>.</p>
    <p>The Python values in the table are the ground truth; the JavaScript columns are
    blank without scripting.</p>
  </div>
</noscript>

<h2>Validation fixtures (200 states)</h2>
<p class="note">Each row is a composition (ten integer counts for values 0..9) and the
Python exact EV. On load the page recomputes every row in JavaScript and reports the
maximum absolute difference; the build test requires it to be below 1e-9.</p>
<div class="scroll">{table}</div>

<script id="engine">{engine}</script>
<script>
const FIXTURES = {fixtures_json};
const Q99 = {q99_json};

function readCounts() {{
  const out = [];
  for (let v = 0; v < 10; v++) {{
    const el = document.getElementById("c" + v);
    out.push(Math.max(0, Math.floor(Number(el.value) || 0)));
  }}
  return out;
}}
function writeCounts(counts) {{
  for (let v = 0; v < 10; v++) document.getElementById("c" + v).value = counts[v];
}}
function fmt(x) {{ return (x >= 0 ? "+" : "") + (100 * x).toFixed(3) + "%"; }}

function nearestQ99(decks, remaining) {{
  const rows = Q99.filter(r => r.deck === decks);
  if (!rows.length) return null;
  let best = null, bestd = Infinity;
  for (const r of rows) {{
    const d = Math.abs(r.n - remaining);
    if (d < bestd) {{ bestd = d; best = r; }}
  }}
  return best;
}}

function update() {{
  const decks = Number(document.getElementById("decks").value);
  const counts = readCounts();
  const remaining = counts.reduce((a, b) => a + b, 0);
  const eb = document.getElementById("eb"), ep = document.getElementById("ep");
  const et = document.getElementById("et"), best = document.getElementById("best");
  const edge = document.getElementById("edge"), q99 = document.getElementById("q99");
  const kelly = document.getElementById("kelly"), stake = document.getElementById("stake");
  const note = document.getElementById("depthnote");
  if (remaining < 6 || remaining > 52 * decks) {{
    for (const el of [eb, ep, et, best, edge, q99, kelly, stake]) el.textContent = "—";
    note.textContent = "The composition must hold between 6 and " + (52 * decks) + " cards.";
    return;
  }}
  const ev = BaccaratEngine.computeEV(counts);
  eb.textContent = fmt(ev[0]); ep.textContent = fmt(ev[1]); et.textContent = fmt(ev[2]);
  const b = Math.max(ev[0], ev[1]);
  best.textContent = fmt(b); edge.textContent = fmt(-b);
  const k = BaccaratEngine.kellyForSide(ev, 1000, 0.5);
  kelly.textContent = k.side ? k.f.toFixed(4) : "no bet";
  stake.textContent = k.side ? k.stake.toFixed(2) : "0";
  const row = nearestQ99(decks, remaining);
  if (row) {{
    q99.textContent = fmt(row.q99);
    note.textContent = "Nearest reported depth: n=" + row.n + " (" +
      (100 * row.p).toFixed(2) + "% penetration); weighted π=" + fmt(row.pi) +
      ", atom P(BEST=0)=" + fmt(row.atom) + ".";
  }} else {{
    q99.textContent = "—";
    note.textContent = "No committed Q(0.99) row for " + decks + " deck(s).";
  }}
}}

function selfTest() {{
  const status = document.getElementById("selftest");
  let maxErr = 0;
  const times = [];
  for (let i = 0; i < FIXTURES.length; i++) {{
    const f = FIXTURES[i];
    const t0 = performance.now();
    const got = BaccaratEngine.computeEV(f.counts);
    times.push(performance.now() - t0);
    for (let k = 0; k < 3; k++) {{
      const err = Math.abs(got[k] - f.ev[k]);
      if (err > maxErr) maxErr = err;
      const cell = document.querySelector("." + ["jsb", "jsp", "jst"][k] + "[data-i='" + i + "']");
      if (cell) cell.textContent = got[k].toFixed(9);
    }}
    const ec = document.querySelector(".err[data-i='" + i + "']");
    if (ec) ec.textContent = maxErr.toExponential(2);
  }}
  times.sort((a, b) => a - b);
  const p50 = times[Math.floor(times.length * 0.5)];
  const p95 = times[Math.floor(times.length * 0.95)];
  const ok = maxErr <= 1e-9 && p95 < 100;
  status.className = "status " + (ok ? "ok" : "bad");
  status.textContent = "Self-test: " + FIXTURES.length + " fixtures, max |JS−Python| = " +
    maxErr.toExponential(2) + "; compute p50 " + p50.toFixed(2) + " ms, p95 " +
    p95.toFixed(2) + " ms" + (ok ? " — pass" : " — FAIL");
}}

document.getElementById("recompute").addEventListener("click", update);
document.getElementById("reset").addEventListener("click", () => {{
  const decks = Number(document.getElementById("decks").value);
  const counts = [16 * decks, ...Array(9).fill(4 * decks)];
  writeCounts(counts);
  update();
}});
document.getElementById("zero").addEventListener("click", () => {{
  writeCounts(Array(10).fill(0));
  update();
}});
document.querySelectorAll("button.rm").forEach(btn => {{
  btn.addEventListener("click", () => {{
    const v = Number(btn.dataset.v);
    const counts = readCounts();
    counts[v] = Math.max(0, counts[v] - 1);
    writeCounts(counts);
    update();
  }});
}});
document.getElementById("decks").addEventListener("change", () => {{
  document.getElementById("reset").click();
}});
document.querySelectorAll("input[type=number]").forEach(el => {{
  el.addEventListener("input", update);
}});
selfTest();
document.getElementById("reset").click();
</script>
</body>
</html>
"""
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / "explorer.html"
    path.write_text(page, encoding="utf-8")
    return path


def rebuild_explorer() -> int:
    out_dir, reports_dir = detect_root()
    path = build_explorer(out_dir, reports_dir)
    size = path.stat().st_size
    print(f"wrote {path} ({size / 1024:.1f} KiB, budget 2048 KiB)")
    return 0 if size < 2 * 1024 * 1024 else 1
