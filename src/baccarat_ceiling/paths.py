"""Locate the committed artifact roots for report, figure, and explorer rebuilds."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def detect_root() -> tuple[Path, Path]:
    """Return ``(artifact_root, reports_root)``, preferring the full campaign."""
    full = ROOT / "artifacts" / "summaries" / "ceiling_cells.csv"
    if full.exists():
        return ROOT / "artifacts", ROOT / "reports"
    smoke = ROOT / "artifacts" / "smoke" / "summaries" / "ceiling_cells.csv"
    if smoke.exists():
        out = ROOT / "artifacts" / "smoke"
        return out, out / "reports"
    return ROOT / "artifacts", ROOT / "reports"
