"""Cell assembly, determinism, labels, and crossing search."""

from dataclasses import asdict

import pytest

from baccarat_ceiling.ceiling import (
    bisection_crossing,
    cell,
    crossing_from_points,
    curve_row,
    depth,
    quantile_function,
    tie_row,
)


@pytest.fixture(scope="module")
def census_result():
    return cell(1, 0.9, mode="census", bootstrap_B=20)


def test_depth_grid_matches_spec():
    assert depth(1, 0.0) == 0
    assert depth(1, 0.25) == 13
    assert depth(1, 0.5) == 26
    assert depth(1, 0.75) == 39
    assert depth(1, 0.9) == 46
    assert depth(2, 0.9) == 94
    assert depth(4, 0.9) == 187
    assert depth(6, 0.9) == 281
    assert depth(8, 0.9) == 374
    assert depth(8, 1.0) == 410


def test_census_cell_structure(census_result):
    s = census_result.summary
    assert s.deck == 1 and s.method == "census"
    assert s.n_removed == 46
    assert s.coverage == 4_915
    assert s.penetration_achieved == pytest.approx(46 / 52)
    assert 0.0 < s.pi_positive < 1.0
    assert 0.0 < s.atom_zero < 1.0
    assert s.pi_positive + s.atom_zero < 1.0
    assert s.p50 <= s.p90 <= s.p99 <= s.p999
    assert s.max_best >= s.p99
    assert s.max_best_weight > 0
    assert s.p99_lo == s.p99_hi == s.p99
    assert len(census_result.extremes) == 20
    assert census_result.extremes[0]["best"] >= census_result.extremes[-1]["best"]


def test_mc_cell_reproducible():
    kwargs = dict(
        M=1000,
        mode="mc",
        chunk_size=500,
        seed_key=(4, 1),
        bootstrap_B=20,
    )
    a = cell(8, 0.5, **kwargs)
    b = cell(8, 0.5, **kwargs)
    assert asdict(a.summary) == asdict(b.summary)
    c = cell(8, 0.5, **{**kwargs, "seed_key": (4, 2)})
    assert (
        a.summary.pi_positive != c.summary.pi_positive
        or a.summary.p99 != c.summary.p99
    )


def test_mc_cell_workers_invariance():
    kwargs = dict(
        M=1000,
        mode="mc",
        chunk_size=250,
        seed_key=(4, 1),
        bootstrap_B=20,
    )
    serial = cell(8, 0.5, workers=1, **kwargs)
    parallel = cell(8, 0.5, workers=4, **kwargs)
    assert asdict(serial.summary) == asdict(parallel.summary)


def test_crossing_from_points():
    points = [(0.25, -0.01, 13), (0.5, -0.005, 26), (0.75, 0.002, 39), (0.9, 0.004, 46)]
    row = crossing_from_points(points, q_label="0.99")
    assert row["exists"] is True
    assert row["p_star"] == 0.75
    assert row["p_star_lo"] == 0.5
    assert row["n_star"] == 39
    none = crossing_from_points([(0.25, -1.0, 13), (0.9, -0.5, 46)])
    assert none["exists"] is False


def test_bisection_crossing():
    def evaluate(p):
        return p - 0.6, int(round(p * 100))

    row = bisection_crossing(8, 0.99, evaluate, lo_p=0.25, hi_p=0.9, tol=0.01)
    assert row["exists"] is True
    assert row["p_star_lo"] <= 0.6 <= row["p_star_hi"] + 1e-12
    assert row["p_star_hi"] - row["p_star_lo"] <= 0.01 + 1e-12

    never = bisection_crossing(8, 0.99, lambda p: (-1.0, 0), lo_p=0.25, hi_p=0.9)
    assert never["exists"] is False


def test_curve_and_tie_rows(census_result):
    curve = curve_row(census_result)
    assert curve["label"] == "exact census"
    assert curve["K_weight"] > 0
    tie = tie_row(census_result)
    assert tie["max_tie"] == 8.0
    assert tie["degenerate_stub_E"] == 8.0
    assert tie["degenerate_stub_weight"] > 0
    assert 0.0 < tie["pi_tie_positive"] < 1.0


def test_quantile_function(census_result):
    rows = quantile_function(census_result, points=1001)
    assert len(rows) == 1001
    assert rows[0]["q"] == 0.0
    assert rows[-1]["q"] == 1.0
    near = min(rows, key=lambda r: abs(r["q"] - 0.99))
    assert near["quantile"] == pytest.approx(census_result.summary.p99, abs=1e-12)
