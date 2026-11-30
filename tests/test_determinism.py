"""Worker-count invariance and byte-identical artifact reproduction."""

import hashlib
import json
import shutil
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

import pytest

from baccarat_ceiling.ceiling import cell

ROOT = Path(__file__).resolve().parents[1]


def test_determinism_across_workers():
    census_serial = cell(1, 0.9, mode="census", chunk_size=1000, workers=1, bootstrap_B=20)
    census_parallel = cell(1, 0.9, mode="census", chunk_size=1000, workers=4, bootstrap_B=20)
    assert asdict(census_serial.summary) == asdict(census_parallel.summary)

    kwargs = dict(
        M=2000,
        mode="mc",
        chunk_size=500,
        seed_key=(4, 1),
        bootstrap_B=20,
    )
    mc_serial = cell(8, 0.5, workers=1, **kwargs)
    mc_parallel = cell(8, 0.5, workers=4, **kwargs)
    assert asdict(mc_serial.summary) == asdict(mc_parallel.summary)


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_artifacts_byte_identical_on_rerun(tmp_path):
    out = tmp_path / "run"
    command = [
        sys.executable,
        "-m",
        "baccarat_ceiling.cli",
        "--smoke",
        "--fast",
        "--out",
        str(out),
    ]
    subprocess.run(command, cwd=ROOT, check=True, capture_output=True)
    snapshot = tmp_path / "snapshot"
    shutil.copytree(out, snapshot)
    subprocess.run(command, cwd=ROOT, check=True, capture_output=True)

    differing = []
    for path in sorted(snapshot.rglob("*")):
        if not path.is_file() or path.name == "manifest.json":
            continue
        rel = path.relative_to(snapshot)
        other = out / rel
        if not other.exists() or _digest(path) != _digest(other):
            differing.append(str(rel))
    assert not differing, differing

    first = json.loads((snapshot / "manifest.json").read_text(encoding="utf-8"))
    second = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    for key in ("generated_utc", "cell_timings", "stage_timings"):
        first.pop(key, None)
        second.pop(key, None)
    assert first == second
