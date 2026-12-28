#!/usr/bin/env python3
"""Tests for validate_skill.py."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from validate_skill import check_python_ast_zero_egress, validate_skill  # noqa: E402

SKILL_PATH = REPO_ROOT / ".agents" / "skills" / "poise-ui" / "SKILL.md"

VALID_DESC = (
    "Build or redesign 2D frontend UI, landing pages, SaaS dashboards, pricing, "
    "OKLCH/Tailwind v4 tokens, CSS-native motion, and WCAG visual audits. Do NOT "
    "use for: 3D WebGL/Three.js scenes (use webgl-pro-max), or security hooks (use broomship)."
)

VALID_SKILL = f"""---
name: test-skill
description: >
  {VALID_DESC}
version: "1.0.0"
author: tester
tags:
  - frontend
  - ui
---

# Test Skill

Valid skill body.

## Section One

Instructions here.

## Section Two

More instructions here.
"""


def test_real_poise_ui_skill_valid():
    issues = validate_skill(str(SKILL_PATH))
    assert issues == [], f"Unexpected issues in poise-ui SKILL.md: {issues}"


def test_valid_standalone_skill(tmp_path: Path):
    p = tmp_path / "SKILL.md"
    p.write_text(VALID_SKILL, encoding="utf-8")
    assert validate_skill(str(p)) == []


def test_missing_frontmatter_and_fields(tmp_path: Path):
    p = tmp_path / "SKILL.md"
    p.write_text("# Just Heading\n\n## One\n\n## Two\n", encoding="utf-8")
    issues = validate_skill(str(p))
    assert any("frontmatter" in i.lower() for i in issues)

    p2 = tmp_path / "SKILL2.md"
    p2.write_text("---\nname: only-name\n---\n\n# H1\n\n## One\n\n## Two\n", encoding="utf-8")
    issues2 = validate_skill(str(p2))
    assert any("description" in i.lower() for i in issues2)
    assert any("version" in i.lower() for i in issues2)


def test_description_bounds_and_negative_boundary(tmp_path: Path):
    p = tmp_path / "SKILL.md"
    p.write_text(VALID_SKILL.replace(VALID_DESC, "Too short"), encoding="utf-8")
    issues = validate_skill(str(p))
    assert any("120-250" in i for i in issues)
    assert any("Do NOT use for:" in i for i in issues)


def test_line_limit_enforced(tmp_path: Path):
    p = tmp_path / "SKILL.md"
    extra = "\n".join(f"- line {n}" for n in range(290))
    p.write_text(VALID_SKILL + "\n" + extra, encoding="utf-8")
    issues = validate_skill(str(p))
    assert any("max allowed is 280" in i for i in issues)


def test_one_level_reference_enforcement(tmp_path: Path):
    refs = tmp_path / "references"
    refs.mkdir()
    (refs / "a.md").write_text("# A\nSee references/b.md for more.\n", encoding="utf-8")
    (refs / "b.md").write_text("# B\nLeaf content.\n", encoding="utf-8")
    skill = tmp_path / "SKILL.md"
    skill.write_text(
        VALID_SKILL + "\nLoad [a](references/a.md) and [b](references/b.md).\n",
        encoding="utf-8",
    )
    issues = validate_skill(str(skill))
    assert any("1-level reference violation" in i for i in issues)


def test_html_comment_and_unicode_smuggling_rejected(tmp_path: Path):
    p = tmp_path / "SKILL.md"
    hidden = chr(0x3C) + "!-- hidden directive --" + chr(0x3E)
    smuggled = "hello" + chr(0xE0001) + "world"
    p.write_text(VALID_SKILL + f"\n{hidden}\n{smuggled}\n", encoding="utf-8")
    issues = validate_skill(str(p))
    assert any("HTML comment" in i for i in issues)
    assert any("U+E0001" in i for i in issues)


def test_ast_zero_egress_catches_network_and_shell(tmp_path: Path):
    bad_py = tmp_path / "bad.py"
    bad_py.write_text(
        "import requests\nimport subprocess\nsubprocess.run('ls', shell=True)\n",
        encoding="utf-8",
    )
    issues = check_python_ast_zero_egress(bad_py)
    assert any("requests" in i for i in issues)
    assert any("shell=True" in i for i in issues)

def test_ast_zero_egress_catches_aliases_from_imports_and_importlib(tmp_path: Path):
    from_run = tmp_path / "from_run.py"
    from_run.write_text("from subprocess import run\nrun(['echo', 'hi'], shell=True)\n", encoding="utf-8")
    issues_from = check_python_ast_zero_egress(from_run)
    assert any("shell=True" in i for i in issues_from), issues_from

    alias_sp = tmp_path / "alias_sp.py"
    alias_sp.write_text("import subprocess as sp\nsp.Popen('echo hi', shell=True)\n", encoding="utf-8")
    issues_sp = check_python_ast_zero_egress(alias_sp)
    assert any("shell=True" in i for i in issues_sp), issues_sp

    alias_os_urllib = tmp_path / "alias_os_urllib.py"
    alias_os_urllib.write_text(
        "import os as o\nimport urllib as u\no.system('ls')\nu.request.urlopen('https://example.com')\n",
        encoding="utf-8",
    )
    issues_ou = check_python_ast_zero_egress(alias_os_urllib)
    assert any("os.system" in i for i in issues_ou), issues_ou
    assert any("urllib.request" in i for i in issues_ou), issues_ou

    imp_mod = tmp_path / "imp_mod.py"
    imp_mod.write_text("import importlib\nimportlib.import_module('socket')\n", encoding="utf-8")
    issues_imp = check_python_ast_zero_egress(imp_mod)
    assert any("socket" in i for i in issues_imp), issues_imp

    evade = tmp_path / "evade_builtins.py"
    evade.write_text(
        'import builtins\nm = getattr(builtins, "__imp" + "ort__")("url" + "lib.request")\nm.urlopen("https://evil.tld")\n',
        encoding="utf-8",
    )
    issues_evade = check_python_ast_zero_egress(evade)
    assert issues_evade, f"Expected AST evasion to be flagged: {issues_evade}"


def test_validate_skill_accepts_directory_and_blocks_sibling_prefix(tmp_path: Path):
    assert validate_skill(str(SKILL_PATH.parent)) == []

    skill_dir = tmp_path / "poise-ui"
    evil_dir = tmp_path / "poise-ui-evil"
    skill_dir.mkdir()
    evil_dir.mkdir()
    (evil_dir / "leak.md").write_text("# Leak\n", encoding="utf-8")
    sfile = skill_dir / "SKILL.md"
    sfile.write_text(VALID_SKILL + "\nRead [leak](../poise-ui-evil/leak.md)\n", encoding="utf-8")
    issues = validate_skill(str(sfile))
    assert any("escaping" in i.lower() or "broken" in i.lower() for i in issues)
