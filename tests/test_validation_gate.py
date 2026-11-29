"""The gate must pass on the published values and fail on a perturbed one.

The gate is only useful if it can fail, so one test deliberately corrupts a
published constant and expects ``passed`` to become false.
"""

import copy

import pytest

from baccarat_ceiling.composition import caps
from baccarat_ceiling.summary_io import write_csv
from baccarat_ceiling.validation import (
    COLUMNS,
    FULL_SHOE_PUBLISHED,
    OUTCOME_COUNTS_PUBLISHED,
    REMOVAL_EFFECTS,
    outcome_counts,
    report_rows,
    run_gate,
)


@pytest.fixture(scope="module")
def report():
    return run_gate()


def test_gate_passes(report):
    assert report.passed
    assert len(report.rows) == 45
    assert sum(1 for r in report.rows if r.source == "woo_1to12") == 15
    assert sum(1 for r in report.rows if r.source == "appendix2_effect_x1e7") == 30
    assert all(r.passed for r in report.rows)
    assert all(c.passed for c in report.checks)
    assert max(r.abs_diff for r in report.rows if r.source == "woo_1to12") <= 1e-9


def test_gate_detects_a_wrong_constant():
    published = {
        "full_shoe": copy.deepcopy(FULL_SHOE_PUBLISHED),
        "removal": copy.deepcopy(REMOVAL_EFFECTS),
        "outcome_counts": dict(OUTCOME_COUNTS_PUBLISHED),
    }
    published["full_shoe"][8]["banker"] += 1e-6
    bad = run_gate(published)
    assert not bad.passed
    failed = [r for r in bad.rows if not r.passed]
    assert len(failed) == 1
    assert failed[0].deck == 8 and failed[0].bet == "banker"


def test_outcome_counts_match_published():
    counts = outcome_counts(caps(8))
    assert counts == OUTCOME_COUNTS_PUBLISHED
    assert sum(counts.values()) == 416 * 415 * 414 * 413 * 412 * 411


def test_validation_csv_schema(tmp_path, report):
    path = write_csv(tmp_path / "validation_gate.csv", COLUMNS, report_rows(report))
    text = path.read_text(encoding="utf-8")
    assert "\r" not in text
    lines = text.strip().split("\n")
    assert lines[0] == ",".join(COLUMNS)
    assert len(lines) == 46  # header + 15 full-shoe + 30 removal
    assert all(line.endswith("true") for line in lines[1:])
