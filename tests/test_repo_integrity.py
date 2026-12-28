#!/usr/bin/env python3
"""Repository-wide integrity, multi-agent manifests, zero-egress, cleanliness, and installer tests."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from validate_skill import _scan_forbidden_text, check_python_ast_zero_egress  # noqa: E402


def test_gitignore_does_not_ignore_agents():
    gi = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
    lines = [ln.strip() for ln in gi.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    assert ".agents/" not in lines and ".agents" not in lines


def test_no_legacy_dirs_or_stray_names():
    assert not (REPO_ROOT / "skills").exists()
    assert not (REPO_ROOT / ".claude-plugin" / "manifest.json").exists()

    forbidden_names = ["craft-" + "ui", "ship-" + "guard", "modern-frontend-" + "design"]
    for p in REPO_ROOT.rglob("*"):
        if not p.is_file():
            continue
        if any(part in {".git", ".pytest_cache", "__pycache__"} for part in p.parts):
            continue
        if p.suffix.lower() in {".md", ".json", ".yaml", ".yml", ".py", ".sh", ".ps1", ".svg"}:
            txt = p.read_text(encoding="utf-8")
            for bad in forbidden_names:
                assert bad not in txt, f"Stray legacy identifier '{bad}' found in {p.relative_to(REPO_ROOT)}"


def test_all_seven_multi_agent_manifests():
    expected_entry = ".agents/skills/poise-ui/SKILL.md"
    expected_skill_rel = "./.agents/skills/poise-ui"

    codex_mp = REPO_ROOT / ".agents" / "plugins" / "marketplace.json"
    assert codex_mp.exists(), f"Missing manifest: {codex_mp}"
    cdata = json.loads(codex_mp.read_text(encoding="utf-8"))
    cplug = cdata["plugins"][0]
    assert cplug["name"] == "poise-ui"
    assert cplug["version"] == "1.0.0"
    assert "skills" not in cplug
    assert cplug["source"] == {"source": "local", "path": "./"}
    assert cplug["policy"]["installation"] == "AVAILABLE"
    assert cplug["policy"]["authentication"] == "ON_INSTALL"
    assert cplug["category"]

    claude_mp = REPO_ROOT / ".claude-plugin" / "marketplace.json"
    assert claude_mp.exists(), f"Missing manifest: {claude_mp}"
    data = json.loads(claude_mp.read_text(encoding="utf-8"))
    plug = data["plugins"][0]
    assert plug["name"] == "poise-ui"
    assert plug["version"] == "1.0.0"
    assert plug["skills"] == [expected_skill_rel]

    for path in (
        REPO_ROOT / ".claude-plugin" / "plugin.json",
        REPO_ROOT / ".cursor-plugin" / "plugin.json",
        REPO_ROOT / ".codex-plugin" / "plugin.json",
    ):
        assert path.exists(), f"Missing manifest: {path}"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["name"] == "poise-ui"
        assert data["version"] == "1.0.0"
        assert isinstance(data.get("author"), dict) and data["author"].get("name")
        assert data["skills"] == expected_skill_rel

    gemini = json.loads((REPO_ROOT / "gemini-extension.json").read_text(encoding="utf-8"))
    assert gemini["name"] == "poise-ui"
    assert gemini["version"] == "1.0.0"
    assert gemini["contextFileName"] == expected_entry

    skill_openai_yaml = REPO_ROOT / ".agents" / "skills" / "poise-ui" / "agents" / "openai.yaml"
    assert skill_openai_yaml.exists()
    sytxt = skill_openai_yaml.read_text(encoding="utf-8")
    assert "display_name:" in sytxt
    assert "short_description:" in sytxt
    assert "default_prompt:" in sytxt
    assert not (REPO_ROOT / "agents" / "openai.yaml").exists()


def test_readme_and_hero_assets():
    for rel in (
        "assets/social-preview.jpg",
        "benchmarks/screenshots/baseline/desktop.png",
        "benchmarks/screenshots/with_skill/desktop.png",
        "benchmarks/screenshots/with_skill/mobile.png",
    ):
        asset = REPO_ROOT / rel
        assert asset.is_file() and asset.stat().st_size > 0, f"Missing or empty {rel}"
    assert (REPO_ROOT / "assets/social-preview.jpg").stat().st_size < 1_000_000
    assert not (REPO_ROOT / "assets/banner.jpg").exists()
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "benchmarks/screenshots/baseline/desktop.png" in readme
    assert "benchmarks/screenshots/with_skill/desktop.png" in readme
    assert "benchmarks/screenshots/with_skill/mobile.png" in readme
    assert "img.shields.io" not in readme
    assert not re.search(r"(?m)^\s*<div\b", readme, re.IGNORECASE)
    assert "```mermaid" not in readme.lower()
    for heading in (
        "## Table of Contents",
        "## How it works",
        "## Installation",
        "## The Basic Workflow",
        "## Benchmarks & Proof",
        "## What's Inside",
        "## Philosophy",
        "## Changelog",
        "## Updating",
        "## License",
    ):
        assert heading in readme, f"Missing heading '{heading}' in README.md"


def test_zero_egress_and_cleanliness_across_repo():
    for p in REPO_ROOT.rglob("*"):
        if not p.is_file():
            continue
        if any(part in {".git", ".pytest_cache", "__pycache__"} for part in p.parts):
            continue
        if p.suffix.lower() == ".py":
            issues = check_python_ast_zero_egress(p)
            assert issues == [], f"AST zero-egress/cleanliness issue in {p}: {issues}"
        elif p.suffix.lower() in {".md", ".json", ".yaml", ".yml", ".sh", ".ps1", ".svg"}:
            txt = p.read_text(encoding="utf-8")
            issues = _scan_forbidden_text(txt, str(p.relative_to(REPO_ROOT)))
            assert issues == [], f"Cleanliness issue in {p}: {issues}"


def test_installers_copy_only_and_dry_run(tmp_path: Path):
    network_re = re.compile(r"\b(curl|wget|Invoke-WebRequest|Invoke-RestMethod|iwr|irm)\b", re.IGNORECASE)
    for inst in (REPO_ROOT / "install.sh", REPO_ROOT / "install.ps1"):
        assert inst.exists()
        txt = inst.read_text(encoding="utf-8")
        assert not network_re.search(txt), f"Network command found in {inst.name}"

    if (REPO_ROOT / ".git").exists() and shutil.which("git"):
        ls = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "ls-files", "-s", "install.sh"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert ls.returncode == 0
        assert ls.stdout.strip().startswith("100755 "), f"install.sh must be 100755 in git: {ls.stdout}"

    if shutil.which("powershell"):
        dry = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(REPO_ROOT / "install.ps1"), "--dry-run"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert dry.returncode == 0, dry.stdout + dry.stderr
        assert "dry-run" in dry.stdout.lower()

        target = tmp_path / "copied-poise-ui"
        copy_run = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(REPO_ROOT / "install.ps1"), "--target", str(target)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert copy_run.returncode == 0, copy_run.stdout + copy_run.stderr
        assert (target / "SKILL.md").exists()

    bash_candidates = []
    which_bash = shutil.which("bash")
    if which_bash:
        bash_candidates.append(which_bash)
    which_git = shutil.which("git")
    if which_git:
        git_bash = Path(which_git).resolve().parent.parent / "bin" / "bash.exe"
        if git_bash.exists():
            bash_candidates.append(str(git_bash))
    bash_exe = None
    for cand in bash_candidates:
        probe = subprocess.run([cand, "-c", "echo ok"], capture_output=True, text=True, check=False)
        if probe.returncode == 0 and "ok" in probe.stdout:
            bash_exe = cand
            break
    if bash_exe:
        dry_sh = subprocess.run(
            [bash_exe, str(REPO_ROOT / "install.sh"), "--dry-run"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert dry_sh.returncode == 0, dry_sh.stdout + dry_sh.stderr
