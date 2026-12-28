#!/usr/bin/env python3
"""Tests for visual_audit.py (static mode, URL security gate, and live Playwright Chromium)."""

from __future__ import annotations

import functools
import http.server
import json
import subprocess
import sys
import threading
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
VISUAL_AUDIT = REPO_ROOT / "scripts" / "visual_audit.py"
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from visual_audit import validate_local_url  # noqa: E402


def _run_audit(*args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(VISUAL_AUDIT), *args, "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    data = json.loads(proc.stdout)
    return proc.returncode, data


def test_url_security_gate():
    assert validate_local_url("http://127.0.0.1:3000")[0] is True
    assert validate_local_url("http://localhost:8080/app")[0] is True
    assert validate_local_url("file:///tmp/index.html")[0] is True
    assert validate_local_url("https://example.com")[0] is False
    assert validate_local_url("http://169.254.169.254/latest")[0] is False
    assert validate_local_url("javascript:alert(1)")[0] is False

    code, data = _run_audit("--url", "https://example.com")
    assert code == 2
    assert data["status"] == "FAIL"
    assert any(v["rule"] == "url-security-gate" for v in data["violations"])


def test_missing_args_exits_2():
    code, data = _run_audit()
    assert code == 2
    assert data["status"] == "FAIL"


def test_static_clean_project_passes_and_ignores_id_selectors(tmp_path: Path):
    (tmp_path / "globals.css").write_text(
        """
:root {
  --bg: oklch(12% 0.02 265);
  --fg: oklch(96% 0.01 95);
}
#cafe { color: var(--fg); }
#deadbeef { background: var(--bg); }
.panel { animation: fade 200ms ease; }
@keyframes fade { from { opacity: 0; } to { opacity: 1; } }
:focus-visible { outline: 2px solid var(--fg); }
@media (prefers-reduced-motion: reduce) { .panel { animation: none; } }
""",
        encoding="utf-8",
    )
    (tmp_path / "page.tsx").write_text(
        """
import { cookies } from "next/headers";
export default async function Page() {
  const store = await cookies();
  return (
    <main>
      <a href="#cafe">Jump</a>
      <img src="/hero.svg" alt="Hero preview" />
      <label htmlFor="email">Email</label>
      <input id="email" type="email" />
      <button type="submit">Submit</button>
    </main>
  );
}
""",
        encoding="utf-8",
    )
    code, data = _run_audit("--static-dir", str(tmp_path))
    assert code == 0, data
    assert data["status"] == "PASS"
    assert data["checks"]["static"]["hardcoded_hex_count"] == 0


def test_static_catches_hex_a11y_motion_and_nextjs16(tmp_path: Path):
    (tmp_path / "package.json").write_text('{"scripts":{"lint":"next lint"}}', encoding="utf-8")
    (tmp_path / "middleware.ts").write_text("export function middleware() {}\n", encoding="utf-8")
    (tmp_path / "bad.css").write_text(".box { color: #ff00aa; animation: spin 1s linear; }\n", encoding="utf-8")
    (tmp_path / "bad.tsx").write_text(
        """
export default function Bad() {
  const c = cookies();
  return (
    <div className="bg-[#123456]" style={{ borderColor: "#abcdef" }}>
      <img src="/a.png" />
      <button></button>
      <input type="text" />
    </div>
  );
}
""",
        encoding="utf-8",
    )
    code, data = _run_audit("--static-dir", str(tmp_path))
    assert code == 1
    rules = {v["rule"] for v in data["violations"]}
    assert "hardcoded-hex" in rules
    assert "missing-reduced-motion" in rules
    assert "img-missing-alt" in rules
    assert "interactive-missing-name" in rules
    assert "input-missing-label" in rules
    assert "nextjs16-no-next-lint" in rules
    assert "nextjs16-proxy-rename" in rules
    assert "nextjs16-async-request-api" in rules


@pytest.mark.playwright
def test_live_playwright_pass_and_fail(tmp_path: Path, require_playwright):
    site = tmp_path / "site"
    site.mkdir()

    # Valid local SVG image so naturalWidth > 0
    (site / "badge.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="40" height="40" fill="teal"/></svg>',
        encoding="utf-8",
    )

    pass_html = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Pass Fixture</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background: oklch(14% 0.02 265);
      color: oklch(96% 0.01 95);
      font-family: system-ui, sans-serif;
      padding-top: 72px;
    }
    header {
      position: fixed;
      top: 0; left: 0; right: 0;
      height: 56px;
      padding: 0 20px;
      display: flex;
      align-items: center;
      background: oklch(18% 0.02 265 / 0.9);
    }
    .liquid-glass {
      margin: 24px;
      padding: 24px;
      background: linear-gradient(135deg, oklch(100% 0 0 / 0.08), oklch(100% 0 0 / 0.02));
      border: 1px solid oklch(100% 0 0 / 0.14);
    }
  </style>
</head>
<body>
  <header><nav><a href="#main" style="color: oklch(96% 0.01 95); display: inline-flex; align-items: center; min-height: 28px;">Poise UI</a></nav></header>
  <main id="main">
    <section class="liquid-glass">
      <h1>Accessible Glass Panel</h1>
      <p>Clear foreground text composited cleanly over dark canvas.</p>
      <img src="badge.svg" alt="Badge" width="40" height="40" />
    </section>
  </main>
</body>
</html>
"""
    (site / "pass.html").write_text(pass_html, encoding="utf-8")

    fail_html = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Fail Fixture</title>
  <style>
    body { background: rgb(255, 255, 255); color: rgb(210, 210, 210); margin: 0; }
    .wide { width: 1800px; height: 40px; }
  </style>
</head>
<body>
  <main>
    <p>Low contrast text on white</p>
    <div class="wide">Overflow block</div>
    <img src="does-not-exist.png" alt="Broken" />
  </main>
</body>
</html>
"""
    (site / "fail.html").write_text(fail_html, encoding="utf-8")

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(site))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        out_dir = tmp_path / "artifacts"
        code_pass, data_pass = _run_audit(
            "--url", f"http://127.0.0.1:{port}/pass.html",
            "--out-dir", str(out_dir),
            "--contrast-mode", "aa",
        )
        assert code_pass == 0, data_pass
        assert data_pass["status"] == "PASS"
        assert (out_dir / "desktop.png").exists()
        assert (out_dir / "mobile.png").exists()

        code_fail, data_fail = _run_audit(
            "--url", f"http://127.0.0.1:{port}/fail.html",
            "--contrast-mode", "aa",
        )
        assert code_fail == 1, data_fail
        assert data_fail["status"] == "FAIL"
        rules = {v["rule"] for v in data_fail["violations"]}
        assert "horizontal-overflow" in rules
        assert "wcag-contrast" in rules
        assert "broken-image" in rules
    finally:
        server.shutdown()
        server.server_close()

def test_static_ignores_url_hash_fragments_but_catches_real_hex(tmp_path: Path):
    (tmp_path / "icons.css").write_text(
        ".icon { fill: url(#cafe); background-image: url(/icons/sprite.svg#feed); }\n",
        encoding="utf-8",
    )
    (tmp_path / "Icon.tsx").write_text(
        'export function Icon() { return <div style={{ background: "url(/sprite.svg#cafe)" }} />; }\n',
        encoding="utf-8",
    )
    code_clean, data_clean = _run_audit("--static-dir", str(tmp_path))
    assert code_clean == 0, data_clean
    assert data_clean["checks"]["static"]["hardcoded_hex_count"] == 0

    (tmp_path / "mixed.css").write_text(
        ".hero { background: url(/sprite.svg#cafe) #123456; color: #ff00ff; }\n",
        encoding="utf-8",
    )
    code_bad, data_bad = _run_audit("--static-dir", str(tmp_path))
    assert code_bad == 1, data_bad
    assert data_bad["checks"]["static"]["hardcoded_hex_count"] == 2


def test_https_loopback_allowed_and_nextjs16_regex_avoids_false_positives(tmp_path: Path):
    ok, _ = validate_local_url("https://localhost:3000")
    assert ok is True
    ok2, _ = validate_local_url("https://127.0.0.1:8443")
    assert ok2 is True

    src = tmp_path / "src"
    src.mkdir()
    (src / "page.tsx").write_text(
        "const headers = () => ({ 'x-ok': '1' });\n"
        "export async function load() {\n"
        "  const c = await   cookies();\n"
        "  return { c, h: headers() };\n"
        "}\n",
        encoding="utf-8",
    )
    code, report = _run_audit("--static-dir", str(src))
    assert code == 0, report
    rules = [v["rule"] for v in report["violations"]]
    assert "nextjs16-async-request-api" not in rules


def test_static_catches_rgb_hsl_clickable_div_target_size_glass_text_and_reduced_motion(tmp_path: Path):
    (tmp_path / "Page.tsx").write_text(
        """
export default function BrokenPage() {
  return (
    <main className="animate-pulse">
      <section style={{ color: "rgb(200, 200, 200)", background: "hsl(270, 80%, 50%)" }}>
        <p className="backdrop-blur-xl">Long-form paragraph text rendered directly on heavy glass blur.</p>
        <div onClick={() => console.log("clicked")}>Fake button div</div>
        <button style={{ width: 12, height: 12 }} aria-label="Tiny">x</button>
      </section>
    </main>
  );
}
""",
        encoding="utf-8",
    )
    code, data = _run_audit("--static-dir", str(tmp_path))
    assert code == 1, data
    rules = {v["rule"] for v in data["violations"]}
    assert "hardcoded-rgb-hsl" in rules
    assert data["checks"]["static"]["hardcoded_rgb_hsl_count"] == 2
    assert data["checks"]["static"]["prefers_reduced_motion"] is False
    assert "missing-reduced-motion" in rules
    assert "non-semantic-clickable" in rules
    assert "wcag-target-size" in rules
    assert "liquid-glass-body-text" in rules


def test_static_tsx_without_css_does_not_report_false_prefers_reduced_motion_true(tmp_path: Path):
    (tmp_path / "StaticOnly.tsx").write_text(
        """
export default function StaticOnly() {
  return (
    <main>
      <h1>Static Heading</h1>
      <button type="button" style={{ width: 32, height: 32 }}>Go</button>
      <div role="button" tabIndex={0} onClick={() => {}} onKeyDown={() => {}}>Accessible custom</div>
    </main>
  );
}
""",
        encoding="utf-8",
    )
    code, data = _run_audit("--static-dir", str(tmp_path))
    assert code == 0, data
    assert data["checks"]["static"]["prefers_reduced_motion"] is False
    rules = {v["rule"] for v in data["violations"]}
    assert "non-semantic-clickable" not in rules
    assert "wcag-target-size" not in rules
    assert "liquid-glass-body-text" not in rules
