"""The preregistration must exist before the campaign and match the manifest."""

import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PREREG = ROOT / "docs" / "preregistration.md"


def test_prereg_present_and_complete():
    assert PREREG.exists()
    text = PREREG.read_text(encoding="utf-8")
    for token in ("H1", "H2", "H3", "H4", "H5", "H6", "MDE", "0.152", "20261129"):
        assert token in text, token
    assert "Stopping rule and exclusions" in text
    assert "Kill criteria" in text


def test_prereg_sha_matches_manifest():
    manifest_path = ROOT / "artifacts" / "manifest.json"
    if not manifest_path.exists():
        pytest.skip("full campaign manifest not present yet")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not manifest.get("prereg_sha"):
        pytest.skip("manifest has no prereg_sha (smoke run)")
    commit = subprocess.run(
        ["git", "log", "-1", "--format=%H", "--", "docs/preregistration.md"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    assert manifest["prereg_sha"] == commit
