#!/usr/bin/env python3
"""Tests for poise-ui evals.json and run_evals.py."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
EVALS_PATH = REPO_ROOT / ".agents" / "skills" / "poise-ui" / "evals" / "evals.json"
RUN_EVALS = REPO_ROOT / "scripts" / "run_evals.py"


def load_evals() -> dict:
    assert EVALS_PATH.exists(), f"evals.json not found at {EVALS_PATH}"
    return json.loads(EVALS_PATH.read_text(encoding="utf-8"))


def test_evals_metadata():
    data = load_evals()
    assert data["skill_name"] == "poise-ui"
    assert data["version"] == "1.0.0"
    assert isinstance(data["evals"], list)


def test_positive_and_negative_counts():
    data = load_evals()
    evals = data["evals"]
    pos = [e for e in evals if e.get("type") == "positive" and e.get("expected_trigger") is True]
    neg = [e for e in evals if e.get("type") == "negative" and e.get("expected_trigger") is False]
    assert len(pos) >= 5, f"Expected >= 5 positive evals, got {len(pos)}"
    assert len(neg) >= 5, f"Expected >= 5 negative evals, got {len(neg)}"


def test_negative_boundary_coverage():
    data = load_evals()
    neg_targets = {e.get("expected_skill") for e in data["evals"] if e.get("type") == "negative"}
    assert "webgl-pro-max" in neg_targets
    assert "broomship" in neg_targets
    assert "frontend-design" in neg_targets
    assert "none" in neg_targets


def test_eval_structure_and_unique_ids():
    data = load_evals()
    ids = [ev["id"] for ev in data["evals"]]
    assert len(ids) == len(set(ids))
    for ev in data["evals"]:
        assert len(ev["prompt"]) > 20
        assert ev.get("expected_output")
        assert len(ev.get("expectations", [])) >= 1


def test_run_evals_cli_exits_zero():
    proc = subprocess.run(
        [sys.executable, str(RUN_EVALS), str(EVALS_PATH), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "PASS"
    assert payload["skill_name"] == "poise-ui"
    assert payload["positive"] >= 5
    assert payload["negative"] >= 5
    assert len(payload["results"]) == payload["total"]


def test_run_evals_fails_when_skill_description_gutted(tmp_path: Path):
    gutted = tmp_path / "SKILL.md"
    gutted.write_text('---\nname: poise-ui\ndescription: "Generic helper tool."\n---\n# Empty\n', encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(RUN_EVALS), str(EVALS_PATH), "--skill-md", str(gutted), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["metrics"]["positive_recall"] < 100.0
