"""Committed summaries match their schemas; every figure exists at 300 dpi."""

import csv
import json
import struct
from pathlib import Path

from baccarat_ceiling.analysis import (
    BETTING_COLUMNS,
    CEILING_CELL_COLUMNS,
    COUNT_COLUMNS,
    CROSSING_COLUMNS,
    CURVE_COLUMNS,
    ECDF_COLUMNS,
    FULL_SHOE_COLUMNS,
    KELLY_COLUMNS,
    QUANTILE_COLUMNS,
    ROBUST_COLUMNS,
    TIE_COLUMNS,
)
from baccarat_ceiling.paths import detect_root
from baccarat_ceiling.validation import COLUMNS as GATE_COLUMNS

FIGURES = [
    "fig1_validation.png",
    "fig2_ceiling_curve.png",
    "fig3_edge_distribution.png",
    "fig4_crossing.png",
    "fig5_betting.png",
    "fig6_kelly.png",
    "fig7_count_vs_oracle.png",
]


def _header(path: Path) -> list[str]:
    with path.open(newline="", encoding="utf-8") as fh:
        return next(csv.reader(fh))


def _png_dpi(path: Path) -> float:
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    offset = 8
    while offset < len(data):
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        kind = data[offset + 4 : offset + 8]
        if kind == b"pHYs":
            x = struct.unpack(">I", data[offset + 8 : offset + 12])[0]
            return x * 0.0254
        offset += 12 + length
    raise AssertionError(f"no pHYs chunk in {path}")


def test_summaries_match_schema():
    out_dir, _ = detect_root()
    summaries = out_dir / "summaries"
    expected = {
        "validation_gate.csv": GATE_COLUMNS,
        "full_shoe_ev.csv": FULL_SHOE_COLUMNS,
        "ceiling_cells.csv": CEILING_CELL_COLUMNS,
        "ceiling_curve.csv": CURVE_COLUMNS,
        "tie_cells.csv": TIE_COLUMNS,
        "crossing.csv": CROSSING_COLUMNS,
        "quantiles_1deck.csv": QUANTILE_COLUMNS,
        "betting_sim.csv": BETTING_COLUMNS,
        "betting_terminal_ecdf.csv": ECDF_COLUMNS,
        "kelly.csv": KELLY_COLUMNS,
        "count_comparison.csv": COUNT_COLUMNS,
        "robustness.csv": ROBUST_COLUMNS,
    }
    for name, columns in expected.items():
        path = summaries / name
        assert path.exists(), name
        assert _header(path) == columns, name
        text = path.read_text(encoding="utf-8")
        assert "\r" not in text, f"{name} has CR line endings"
    extremes = json.loads((summaries / "extremes.json").read_text(encoding="utf-8"))
    assert extremes, "extremes.json is empty"
    for key, rows in extremes.items():
        assert len(rows) <= 20, key
        for row in rows:
            assert len(row["comp"]) == 10
            assert row["weight"] > 0


def test_all_figures_exist_and_are_300dpi():
    out_dir, _ = detect_root()
    figures = out_dir / "figures"
    for name in FIGURES:
        path = figures / name
        assert path.exists(), name
        assert path.stat().st_size > 1000, name
        assert abs(_png_dpi(path) - 300.0) < 0.5, name


def test_static_fallback_figure_exists():
    out_dir, _ = detect_root()
    fallback = out_dir / "figures" / "fig3_edge_distribution.png"
    assert fallback.exists()
    _, reports = detect_root()
    explorer = reports / "explorer.html"
    assert explorer.exists()
    text = explorer.read_text(encoding="utf-8")
    assert "fig3_edge_distribution.png" in text
