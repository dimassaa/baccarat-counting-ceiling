"""The embedded JS engine matches Python and meets its size/time budgets."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from baccarat_ceiling.explorer_js import fixtures
from baccarat_ceiling.paths import detect_root

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
ENGINE = ROOT / "src" / "baccarat_ceiling" / "explorer_engine.js"
BENCH = ROOT / "scripts" / "explorer_bench.js"


@pytest.fixture(scope="module")
def bench(tmp_path_factory):
    if NODE is None:
        pytest.skip("node is not installed; the JS budget cannot be measured")
    directory = tmp_path_factory.mktemp("explorer")
    fixture_path = directory / "fixtures.json"
    fixture_path.write_text(json.dumps(fixtures()), encoding="utf-8")
    result = subprocess.run(
        [NODE, str(BENCH), str(ENGINE), str(fixture_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def test_js_engine_matches_python_fixtures(bench):
    assert bench["fixtures"] == 200
    assert bench["max_abs_error"] <= 1e-9


def test_explorer_compute_budget(bench):
    assert bench["p95_ms"] < 100.0
    assert bench["p50_ms"] < 100.0


def test_explorer_size_budget():
    _, reports = detect_root()
    page = reports / "explorer.html"
    assert page.exists()
    assert page.stat().st_size < 2 * 1024 * 1024


def test_explorer_static_fallback_exists():
    _, reports = detect_root()
    page = reports / "explorer.html"
    text = page.read_text(encoding="utf-8")
    assert "<noscript" in text
    assert "fig3_edge_distribution.png" in text
    assert "id='fixtures'" in text
    assert text.count("data-i=") >= 200
    assert "function computeEV" in text
    assert "Self-test" in text
