#!/usr/bin/env python3
"""
Validate SKILL.md structure, 1-level references, Unicode/HTML comment cleanliness,
and zero-egress AST safety across all skill and repo-root Python scripts.

Usage: python validate_skill.py <path-to-SKILL.md> [--max-lines N]
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

BANNED_IMPORTS = {
    "requests",
    "httpx",
    "aiohttp",
    "urllib.request",
    "urllib3",
    "http.client",
    "socket",
    "ftplib",
    "smtplib",
    "telnetlib",
    "paramiko",
    "ctypes",
}
BANNED_BUILTINS = {"eval", "exec", "compile", "__import__"}
OPTIONAL_HELPERS = {"validate_skill.py", "run_evals.py", "__init__.py"}


def _parse_frontmatter(fm_text: str) -> dict[str, object]:
    """Parse minimal YAML frontmatter (including nested metadata:) without third-party dependencies."""
    result: dict[str, object] = {}
    lines = fm_text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not m:
            i += 1
            continue
        key, val = m.group(1), m.group(2).strip()
        if val in {">", ">-", "|", "|-"}:
            block: list[str] = []
            i += 1
            while i < len(lines) and (lines[i].startswith("  ") or lines[i].startswith("\t") or not lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            if val.startswith(">"):
                result[key] = " ".join(part for part in block if part).strip()
            else:
                result[key] = "\n".join(block).strip()
            continue
        if val == "":
            i += 1
            if i < len(lines) and re.match(r"^\s+-\s+", lines[i]):
                items: list[str] = []
                while i < len(lines) and re.match(r"^\s+-\s+", lines[i]):
                    items.append(re.sub(r"^\s+-\s+", "", lines[i]).strip().strip("'\""))
                    i += 1
                result[key] = items
            else:
                nested: dict[str, object] = {}
                cur_sub: str | None = None
                while i < len(lines) and (lines[i].startswith("  ") or lines[i].startswith("\t") or not lines[i].strip()):
                    sub_raw = lines[i]
                    sub_s = sub_raw.strip()
                    if not sub_s or sub_s.startswith("#"):
                        i += 1
                        continue
                    if sub_s.startswith("- ") and cur_sub:
                        prev = nested.get(cur_sub)
                        item = sub_s[2:].strip().strip("'\"")
                        if isinstance(prev, list):
                            prev.append(item)
                        else:
                            nested[cur_sub] = [item]
                        i += 1
                        continue
                    sm = re.match(r"^\s+([A-Za-z0-9_-]+)\s*:\s*(.*)$", sub_raw)
                    if sm:
                        cur_sub = sm.group(1)
                        sval = sm.group(2).strip()
                        if not sval:
                            nested[cur_sub] = []
                        elif sval.startswith("[") and sval.endswith("]"):
                            nested[cur_sub] = [x.strip().strip("'\"") for x in sval[1:-1].split(",") if x.strip()]
                        else:
                            nested[cur_sub] = sval.strip("'\"")
                    i += 1
                result[key] = nested
            continue
        if val.startswith("[") and val.endswith("]"):
            result[key] = [x.strip().strip("'\"") for x in val[1:-1].split(",") if x.strip()]
            i += 1
            continue
        if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
            val = val[1:-1]
        result[key] = val
        i += 1

    meta_block = result.get("metadata")
    if isinstance(meta_block, dict):
        for mk, mv in meta_block.items():
            if mk not in result and mv:
                result[mk] = mv
    return result


def _scan_forbidden_text(text: str, label: str) -> list[str]:
    issues: list[str] = []
    # Scan for Unicode tags U+E0000-U+E007F, zero-width U+200B-U+200F, U+2060, U+FEFF, bidi U+202A-U+202E, U+2066-U+2069
    for idx, ch in enumerate(text):
        cp = ord(ch)
        if (
            0xE0000 <= cp <= 0xE007F
            or 0x200B <= cp <= 0x200F
            or cp in {0x2060, 0xFEFF}
            or 0x202A <= cp <= 0x202E
            or 0x2066 <= cp <= 0x2069
        ):
            line_no = text[:idx].count("\n") + 1
            issues.append(f"Forbidden invisible/Unicode tag or bidi char U+{cp:04X} in {label}:{line_no}")
            break

    # Scan for hidden HTML comments outside fenced code blocks
    no_code = re.sub(r"```[\s\S]*?```", "", text)
    if re.search(r"\x3c!--[\s\S]*?--\x3e", no_code):
        issues.append(f"Hidden HTML comment found in {label}")
    return issues


def _resolve_dotted_name(node: ast.AST, aliases: dict[str, str]) -> str | None:
    """Resolve an ast.Name or ast.Attribute chain using tracked import aliases."""
    if isinstance(node, ast.Name):
        return aliases.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        base = _resolve_dotted_name(node.value, aliases)
        if base:
            return f"{base}.{node.attr}"
    return None


def _is_banned_module(mod_name: str) -> bool:
    return mod_name in BANNED_IMPORTS or any(mod_name.startswith(b + ".") for b in BANNED_IMPORTS)


_SENSITIVE_ATTR_OWNERS = {"builtins", "__builtins__", "importlib", "os", "subprocess"}
_DANGEROUS_ATTRS = {
    "__import__",
    "eval",
    "exec",
    "compile",
    "import_module",
    "system",
    "popen",
    "urlopen",
    "urlretrieve",
}
_EGRESS_BINS = {"curl", "wget", "nc", "netcat", "ncat", "ssh", "scp", "sftp", "ftp", "telnet"}


def _resolve_str_expr(node: ast.AST | None, string_vars: dict[str, str], depth: int = 0) -> str | None:
    if node is None or depth > 6:
        return None
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        return string_vars.get(node.id)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _resolve_str_expr(node.left, string_vars, depth + 1)
        right = _resolve_str_expr(node.right, string_vars, depth + 1)
        return (left + right) if (left is not None and right is not None) else None
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for v in node.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                parts.append(v.value)
            elif isinstance(v, ast.FormattedValue):
                r = _resolve_str_expr(v.value, string_vars, depth + 1)
                if r is None:
                    return None
                parts.append(r)
            else:
                return None
        return "".join(parts)
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "join"
        and len(node.args) == 1
        and isinstance(node.args[0], (ast.List, ast.Tuple))
    ):
        sep = _resolve_str_expr(node.func.value, string_vars, depth + 1)
        if sep is None:
            return None
        items: list[str] = []
        for elt in node.args[0].elts:
            r = _resolve_str_expr(elt, string_vars, depth + 1)
            if r is None:
                return None
            items.append(r)
        return sep.join(items)
    return None


def _resolve_callable(node: ast.AST, aliases: dict[str, str], string_vars: dict[str, str]) -> str | None:
    dotted = _resolve_dotted_name(node, aliases)
    if dotted:
        return dotted
    if isinstance(node, ast.Call):
        fn = _resolve_callable(node.func, aliases, string_vars)
        if fn in {"getattr", "builtins.getattr"} and len(node.args) >= 2:
            owner = (_resolve_callable(node.args[0], aliases, string_vars) or "").split(".")[0]
            attr = _resolve_str_expr(node.args[1], string_vars)
            return f"{owner}.{attr}" if attr else f"{owner}.<dynamic>"
    if isinstance(node, ast.Subscript):
        owner = _resolve_callable(node.value, aliases, string_vars) or ""
        key = _resolve_str_expr(node.slice, string_vars)
        if owner in {"builtins.__dict__", "__builtins__", "builtins"}:
            return f"builtins.{key}" if key else "builtins.<dynamic>"
    return None


def check_python_ast_zero_egress(py_path: Path) -> list[str]:
    issues: list[str] = []
    try:
        src = py_path.read_text(encoding="utf-8")
    except Exception as exc:
        return [f"Could not read {py_path}: {exc}"]

    issues.extend(_scan_forbidden_text(src, str(py_path)))

    try:
        tree = ast.parse(src, filename=str(py_path))
    except SyntaxError as exc:
        return [f"Syntax error in {py_path}: {exc}"]

    aliases: dict[str, str] = {"builtins": "builtins", "__builtins__": "builtins"}
    string_vars: dict[str, str] = {}
    subprocess_runners = {"run", "Popen", "call", "check_output", "check_call"}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.name
                local = alias.asname or name.split(".")[0]
                bound = name if alias.asname else name.split(".")[0]
                if alias.asname or local not in aliases:
                    aliases[local] = bound
                if _is_banned_module(name):
                    issues.append(f"Banned egress/unsafe import '{name}' in {py_path}:{node.lineno}")
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if _is_banned_module(mod):
                issues.append(f"Banned egress/unsafe import from '{mod}' in {py_path}:{node.lineno}")
            for alias in node.names:
                local = alias.asname or alias.name
                full = f"{mod}.{alias.name}" if mod else alias.name
                aliases[local] = full
                if _is_banned_module(full):
                    issues.append(f"Banned egress/unsafe import '{full}' in {py_path}:{node.lineno}")

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            vname = node.targets[0].id
            sval = _resolve_str_expr(node.value, string_vars)
            if sval is not None:
                string_vars[vname] = sval
            else:
                target = _resolve_callable(node.value, aliases, string_vars)
                if target:
                    aliases[vname] = target

    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            resolved_attr = _resolve_dotted_name(node, aliases)
            if resolved_attr and _is_banned_module(resolved_attr):
                issues.append(f"Banned egress/unsafe reference '{resolved_attr}' in {py_path}:{node.lineno}")
        elif isinstance(node, ast.Subscript):
            owner = _resolve_callable(node.value, aliases, string_vars) or ""
            key = _resolve_str_expr(node.slice, string_vars)
            if owner in {"builtins.__dict__", "__builtins__"} or (
                isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name)
                and node.value.func.id in {"vars", "globals"}
                and key in {"__builtins__", "__import__", "eval", "exec", "compile"}
            ):
                issues.append(f"Banned obfuscated builtins dict lookup ({key or 'dynamic'}) in {py_path}:{node.lineno}")
        elif isinstance(node, ast.Call):
            resolved = _resolve_callable(node.func, aliases, string_vars) or ""
            if resolved in {"getattr", "builtins.getattr"} and len(node.args) >= 2:
                owner = (_resolve_callable(node.args[0], aliases, string_vars) or "").split(".")[0]
                attr = _resolve_str_expr(node.args[1], string_vars)
                if (owner in _SENSITIVE_ATTR_OWNERS and (attr is None or attr in _DANGEROUS_ATTRS or (owner == "subprocess" and attr in subprocess_runners))) or attr in _DANGEROUS_ATTRS:
                    issues.append(f"Banned dynamic getattr({owner}, {attr or '<dynamic>'}) in {py_path}:{node.lineno}")

            if resolved in BANNED_BUILTINS or resolved in {f"builtins.{b}" for b in BANNED_BUILTINS} or resolved == "builtins.<dynamic>":
                issues.append(f"Banned builtin call '{resolved}()' in {py_path}:{node.lineno}")
            if resolved in {"os.system", "os.popen"}:
                issues.append(f"Banned call '{resolved}()' in {py_path}:{node.lineno}")
            if resolved in {"importlib.import_module", "importlib.__import__"}:
                mod_arg = node.args[0] if node.args else next((kw.value for kw in node.keywords if kw.arg == "name"), None)
                target_mod = _resolve_str_expr(mod_arg, string_vars)
                if target_mod is not None:
                    if _is_banned_module(target_mod):
                        issues.append(f"Banned dynamic import 'importlib.import_module({target_mod!r})' in {py_path}:{node.lineno}")
                else:
                    issues.append(f"Dynamic non-constant 'importlib.import_module()' in {py_path}:{node.lineno}")
            runner_tail = resolved.split(".")[-1]
            if (resolved.startswith("subprocess.") or runner_tail in subprocess_runners) and node.args:
                arg0 = node.args[0]
                if isinstance(arg0, (ast.List, ast.Tuple)) and arg0.elts:
                    first = _resolve_str_expr(arg0.elts[0], string_vars)
                    if first and Path(first).name.lower().removesuffix(".exe") in _EGRESS_BINS:
                        issues.append(f"Banned subprocess egress binary '{first}' in {py_path}:{node.lineno}")
            has_shell_true = any(
                kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True
                for kw in node.keywords
            )
            if has_shell_true:
                if resolved.startswith("subprocess.") or runner_tail in subprocess_runners:
                    issues.append(f"Banned '{resolved or runner_tail}(..., shell=True)' in {py_path}:{node.lineno}")
    return issues

def validate_skill(filepath: str, max_lines: int | None = None) -> list[str]:
    """Validate a SKILL.md file (or skill directory) and its bundle. Returns list of issues found."""
    issues: list[str] = []
    path = Path(filepath)
    if path.is_dir():
        path = path / "SKILL.md"

    if not path.is_file():
        return [f"File not found: {path}"]

    content = path.read_text(encoding="utf-8")
    issues.extend(_scan_forbidden_text(content, path.name))

    # Frontmatter
    frontmatter_match = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
    skill_name = ""
    if not frontmatter_match:
        issues.append("Missing YAML frontmatter (--- ... ---)")
    else:
        fm = _parse_frontmatter(frontmatter_match.group(1))
        for key in ("name", "description", "version", "author", "tags"):
            if key not in fm or not fm[key]:
                issues.append(f"Frontmatter missing '{key}' field")

        skill_name = str(fm.get("name", "")).strip()
        desc = str(fm.get("description", "")).strip()
        if desc:
            if not (120 <= len(desc) <= 250):
                issues.append(f"Description length must be 120-250 chars (got {len(desc)})")
            if "Do NOT use for:" not in desc:
                issues.append("Description must include 'Do NOT use for:' negative boundary")

    # Line count cap
    effective_max = max_lines
    if effective_max is None:
        effective_max = 250 if skill_name == "broomship" else 280
    lines = content.splitlines()
    if len(lines) > effective_max:
        issues.append(f"Skill is {len(lines)} lines — max allowed is {effective_max} lines")

    # Headings outside fenced code blocks
    content_no_code = re.sub(r"```[\s\S]*?```", "", content)
    h1_count = len(re.findall(r"^# ", content_no_code, re.MULTILINE))
    if h1_count == 0:
        issues.append("No H1 heading found")
    elif h1_count > 1:
        issues.append(f"Multiple H1 headings found ({h1_count}) — use only one")

    h2_count = len(re.findall(r"^## ", content_no_code, re.MULTILINE))
    if h2_count < 2:
        issues.append(f"Need at least 2 H2 sections (found {h2_count})")

    skill_dir = path.parent.resolve()

    # Validate relative markdown links and backticked local paths in SKILL.md
    for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", content_no_code):
        target = m.group(1).strip().split("#")[0]
        if not target or target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        resolved = (skill_dir / target).resolve()
        try:
            resolved.relative_to(skill_dir)
        except ValueError:
            issues.append(f"Broken or escaping relative link in SKILL.md: {target}")
            continue
        if not resolved.exists():
            issues.append(f"Broken or escaping relative link in SKILL.md: {target}")

    for m in re.finditer(r"`((?:references|scripts|assets)/[A-Za-z0-9_./-]+)`", content):
        target = m.group(1)
        resolved = (skill_dir / target).resolve()
        try:
            resolved.relative_to(skill_dir)
        except ValueError:
            issues.append(f"Broken local path reference in SKILL.md: {target}")
            continue
        if not resolved.exists():
            issues.append(f"Broken local path reference in SKILL.md: {target}")

    # Recursive references validation (1-level depth + line caps + cleanliness)
    refs_dir = skill_dir / "references"
    if refs_dir.is_dir():
        for ref_file in sorted(refs_dir.rglob("*.md")):
            rel_posix = ref_file.relative_to(skill_dir).as_posix()
            if rel_posix not in content:
                issues.append(f"Unreferenced file under references/: {rel_posix} is not mentioned in SKILL.md")
            ref_text = ref_file.read_text(encoding="utf-8")
            issues.extend(_scan_forbidden_text(ref_text, rel_posix))
            if ref_file.parent.name == "aesthetics" and len(ref_text.splitlines()) > 120:
                issues.append(f"Aesthetic file {rel_posix} exceeds 120 lines ({len(ref_text.splitlines())})")
            ref_no_code = re.sub(r"```[\s\S]*?```", "", ref_text)
            if re.search(r"references/[A-Za-z0-9_./-]+\.md", ref_no_code):
                issues.append(f"1-level reference violation: {rel_posix} references another file in references/")

    # Assets directory validation
    assets_dir = skill_dir / "assets"
    if assets_dir.is_dir():
        for asset_file in sorted(assets_dir.rglob("*")):
            if asset_file.is_file() and asset_file.stat().st_size == 0:
                issues.append(f"Empty asset file: {asset_file.relative_to(skill_dir).as_posix()}")

    # Scripts validation (SKILL.md mention for agent-invoked scripts + zero-egress AST check)
    py_files_to_check: list[Path] = []
    scripts_dir = skill_dir / "scripts"
    if scripts_dir.is_dir():
        for pyf in sorted(scripts_dir.rglob("*.py")):
            py_files_to_check.append(pyf)
            if pyf.name not in OPTIONAL_HELPERS:
                rel_script = pyf.relative_to(skill_dir).as_posix()
                if rel_script not in content and pyf.name not in content:
                    issues.append(f"Agent script {rel_script} is not mentioned in SKILL.md")

    # Also inspect repo-root scripts/ if skill lives under .agents/skills/<name>/
    if len(skill_dir.parents) >= 3 and skill_dir.parents[1].name == ".agents":
        repo_root = skill_dir.parents[2]
        repo_scripts = repo_root / "scripts"
        if repo_scripts.is_dir():
            for pyf in sorted(repo_scripts.rglob("*.py")):
                py_files_to_check.append(pyf)

    for pyf in py_files_to_check:
        issues.extend(check_python_ast_zero_egress(pyf))

    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate SKILL.md and skill bundle.")
    parser.add_argument("filepath", help="Path to SKILL.md")
    parser.add_argument("--max-lines", type=int, default=None, help="Override max allowed lines")
    args = parser.parse_args(argv)

    issues = validate_skill(args.filepath, max_lines=args.max_lines)
    if issues:
        print(f"Found {len(issues)} issue(s) in {args.filepath}:\n")
        for i, issue in enumerate(issues, 1):
            print(f"  {i}. {issue}")
        return 1
    print(f"OK {args.filepath} is valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
