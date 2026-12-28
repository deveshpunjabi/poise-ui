#!/usr/bin/env python3
"""
Visual & static audit gate for poise-ui.
Zero-egress: only loopback (http://127.0.0.1, http://localhost) or file:// URLs are allowed.

Usage:
  python visual_audit.py [--url <loopback-or-file-url>] [--static-dir <dir>]
                         [--out-dir <dir>] [--contrast-mode aa|aaa] [--json]

Exit codes:
  0  Pass (0 errors)
  1  Audit failed (>= 1 error)
  2  CLI error, non-loopback URL, or missing Playwright in --url mode
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ALLOWED_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
STATIC_EXTENSIONS = {".html", ".css", ".tsx", ".jsx", ".ts", ".js"}
SKIP_DIRS = {"node_modules", ".next", "dist", "build", ".git", "__pycache__", ".venv", "venv"}

# Scoped hex patterns (avoid CSS #id selectors and URL #hash fragments)
CSS_HEX_RE = re.compile(
    r"(?:color|background(?:-color|-image)?|border(?:-(?:top|right|bottom|left))?-color|"
    r"border|outline(?:-color)?|fill|stroke|stop-color|box-shadow|text-shadow|"
    r"caret-color|accent-color)\s*:\s*[^;{}\n]*?(#[0-9a-fA-F]{3,8})\b"
)
JS_STYLE_HEX_RE = re.compile(
    r"(?:color|backgroundColor|background|borderColor|fill|stroke|outlineColor|boxShadow)"
    r"\s*:\s*['\"`][^'\"`]*?(#[0-9a-fA-F]{3,8})\b"
)
TW_ARBITRARY_HEX_RE = re.compile(
    r"\b(?:bg|text|border|ring|from|via|to|fill|stroke|outline|decoration|accent|caret|shadow)"
    r"-\[(#[0-9a-fA-F]{3,8})\]"
)

CSS_RGB_HSL_RE = re.compile(
    r"(?:color|background(?:-color|-image)?|border(?:-(?:top|right|bottom|left))?-color|"
    r"border|outline(?:-color)?|fill|stroke|stop-color|box-shadow|text-shadow|"
    r"caret-color|accent-color)\s*:\s*[^;{}\n]*?\b((?:rgba?|hsla?)\(\s*[^)]+\))",
    re.IGNORECASE,
)
JS_STYLE_RGB_HSL_RE = re.compile(
    r"(?:color|backgroundColor|background|borderColor|fill|stroke|outlineColor|boxShadow)"
    r"\s*:\s*['\"`][^'\"`]*?\b((?:rgba?|hsla?)\(\s*[^)]+\))",
    re.IGNORECASE,
)
TW_ARBITRARY_RGB_HSL_RE = re.compile(
    r"\b(?:bg|text|border|ring|from|via|to|fill|stroke|outline|decoration|accent|caret|shadow)"
    r"-\[((?:rgba?|hsla?)\([^]]+\))\]",
    re.IGNORECASE,
)

MOTION_RE = re.compile(
    r"@keyframes\b|animation(?:-timeline)?\s*:|transition\s*:|"
    r"\banimate-(?!none\b)[a-z0-9-]+|\btransition-(?!none\b)[a-z0-9-]+|"
    r"\bmotion\.[a-z]+\b|\bgsap\.(?:to|from|fromTo|timeline)\s*\("
)
REDUCED_MOTION_RE = re.compile(r"prefers-reduced-motion|motion-reduce:|useReducedMotion")
FOCUS_VISIBLE_RE = re.compile(r":focus-visible|focus-visible:")

CLICKABLE_NON_SEMANTIC_RE = re.compile(r"<(div|span)\b([^>]*\bonClick\s*=[^>]*)>", re.IGNORECASE | re.DOTALL)
INTERACTIVE_ROLE_RE = re.compile(
    r"\brole\s*=\s*['\"](?:button|link|tab|menuitem|switch|checkbox|radio|option)['\"]",
    re.IGNORECASE,
)
TABINDEX_RE = re.compile(r"\btabIndex\s*=|\btabindex\s*=", re.IGNORECASE)
KEY_HANDLER_RE = re.compile(r"\bonKey(?:Down|Up|Press)\s*=", re.IGNORECASE)

INTERACTIVE_OPEN_TAG_RE = re.compile(
    r"<(button|a|input)\b([^>]*?)/?>",
    re.IGNORECASE | re.DOTALL,
)
INLINE_DIM_RE = re.compile(
    r"\b(width|height)\s*:\s*(?:['\"]\s*(\d+(?:\.\d+)?)\s*px\s*['\"]|(\d+(?:\.\d+)?)\s*(?:px)?(?=\s*[,};]))",
    re.IGNORECASE,
)
TW_TINY_SIZE_RE = re.compile(
    r"\b(?:size|w|h)-(?:0\.5|1|1\.5|2|2\.5|3|3\.5|4|5)\b|\b(?:size|w|h)-\[(\d+(?:\.\d+)?)px\]"
)
PARAGRAPH_OPEN_TAG_RE = re.compile(r"<p\b([^>]*)>", re.IGNORECASE | re.DOTALL)
GLASS_BLUR_RE = re.compile(r"\bbackdrop-blur(?:-[a-z0-9\[\]]+)?\b|backdrop-filter\s*:\s*[^;\"']*blur\(|backdropFilter\s*:\s*['\"][^'\"]*blur\(", re.IGNORECASE)

IMG_TAG_RE = re.compile(r"<img\b([^>]*)/?>", re.IGNORECASE | re.DOTALL)
ALT_ATTR_RE = re.compile(r"\balt\s*=", re.IGNORECASE)

BUTTON_LINK_RE = re.compile(r"<(button|a)\b([^>]*)>(.*?)</\1>", re.IGNORECASE | re.DOTALL)
ARIA_LABEL_RE = re.compile(r"\b(?:aria-label|aria-labelledby|title)\s*=", re.IGNORECASE)

INPUT_TAG_RE = re.compile(r"<(input|select|textarea)\b([^>]*)/?>", re.IGNORECASE | re.DOTALL)
LABEL_FOR_RE = re.compile(r"<label\b[^>]*\b(?:for|htmlFor)\s*=\s*['\"]([^'\"]+)['\"]", re.IGNORECASE)
WRAPPING_LABEL_RE = re.compile(r"<label\b[^>]*>.*?</label>", re.IGNORECASE | re.DOTALL)

NEXT_LINT_RE = re.compile(r"\bnext\s+lint\b")
MIDDLEWARE_EXPORT_RE = re.compile(r"\bexport\s+(?:async\s+)?function\s+middleware\b")
SYNC_REQ_API_RE = re.compile(
    r"(?<!await\s)(?<!function\s)(?<!const\s)(?<!let\s)(?<!var\s)\b(cookies|headers|draftMode)\s*\(\s*\)(?!\s*=>)"
)
AWAIT_REQ_API_RE = re.compile(r"\bawait\s+(?:cookies|headers|draftMode)\s*\(\s*\)")


def validate_local_url(url: str) -> tuple[bool, str]:
    """Allow only file:// or loopback http(s):// URLs."""
    try:
        parsed = urlparse(url)
    except Exception as exc:
        return False, f"Invalid URL: {exc}"

    scheme = (parsed.scheme or "").lower()
    if scheme == "file":
        return True, ""
    if scheme in {"http", "https"}:
        host = (parsed.hostname or "").lower()
        if host in ALLOWED_LOOPBACK_HOSTS:
            return True, ""
        return False, f"Rejected non-loopback host '{host}'. Only localhost/127.0.0.1/file:// allowed."
    return False, f"Rejected URL scheme '{scheme}'. Only http(s)://127.0.0.1, http(s)://localhost, or file:// allowed."


def _iter_open_tags(text: str, tag_names: set[str]) -> list[tuple[str, str, int]]:
    """Yield (tag_name_lower, attrs_str, start_index) handling JSX {...} arrows and quotes."""
    results: list[tuple[str, str, int]] = []
    n = len(text)
    pat = re.compile(r"<(" + "|".join(sorted(tag_names)) + r")(?=[\s/>])", re.IGNORECASE)
    for m in pat.finditer(text):
        tag = m.group(1).lower()
        i = m.end()
        brace_depth = 0
        in_str: str | None = None
        escape = False
        while i < n:
            ch = text[i]
            if in_str:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == in_str:
                    in_str = None
            else:
                if ch in ("'", '"', "`"):
                    in_str = ch
                elif ch == "{":
                    brace_depth += 1
                elif ch == "}" and brace_depth > 0:
                    brace_depth -= 1
                elif ch == ">" and brace_depth == 0:
                    attrs = text[m.end() : i].rstrip("/")
                    results.append((tag, attrs, m.start()))
                    break
            i += 1
    return results


def _strip_comments(text: str, ext: str) -> str:
    if ext == ".css":
        return re.sub(r"/\*[\s\S]*?\*/", "", text)
    if ext in {".ts", ".tsx", ".js", ".jsx"}:
        text = re.sub(r"/\*[\s\S]*?\*/", "", text)
        return re.sub(r"(?m)^\s*//.*$", "", text)
    return text


def run_static_audit(static_dir: Path) -> tuple[dict, list[dict]]:
    violations: list[dict] = []
    files: list[Path] = []
    for p in sorted(static_dir.rglob("*")):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.suffix.lower() in STATIC_EXTENSIONS or p.name == "package.json":
            files.append(p)

    has_motion = False
    has_reduced_motion = False
    has_css_or_tw = False
    has_focus_visible = False
    has_interactive = False

    hex_hits = 0
    rgb_hsl_hits = 0
    a11y_hits = 0
    nextjs_hits = 0

    for fpath in files:
        rel = fpath.relative_to(static_dir).as_posix()
        try:
            raw = fpath.read_text(encoding="utf-8")
        except Exception as exc:
            violations.append({
                "rule": "static-read-error",
                "severity": "error",
                "detail": f"Unable to read file: {exc}",
                "location": rel,
            })
            continue

        ext = fpath.suffix.lower()
        if fpath.name == "package.json":
            if NEXT_LINT_RE.search(raw):
                nextjs_hits += 1
                violations.append({
                    "rule": "nextjs16-no-next-lint",
                    "severity": "error",
                    "detail": "'next lint' was removed in Next.js 16; use ESLint flat config or Biome.",
                    "location": rel,
                })
            continue

        cleaned = _strip_comments(raw, ext)

        # 1. Scoped hardcoded hex checks (ignore url(...#hash) SVG/sprite fragments)
        hex_scan_text = re.sub(
            r"url\([^)]*\)",
            lambda m: re.sub(r"[^\n]", " ", m.group(0)),
            cleaned,
            flags=re.IGNORECASE,
        )
        for pat in (CSS_HEX_RE, JS_STYLE_HEX_RE, TW_ARBITRARY_HEX_RE):
            for m in pat.finditer(hex_scan_text):
                hex_val = m.group(1)
                line_no = hex_scan_text[:m.start()].count("\n") + 1
                hex_hits += 1
                violations.append({
                    "rule": "hardcoded-hex",
                    "severity": "error",
                    "detail": f"Hardcoded hex color {hex_val} found; use OKLCH :root tokens.",
                    "location": f"{rel}:{line_no}",
                })

        seen_rgb_spans: set[tuple[int, int]] = set()
        for pat in (CSS_RGB_HSL_RE, JS_STYLE_RGB_HSL_RE, TW_ARBITRARY_RGB_HSL_RE):
            for m in pat.finditer(cleaned):
                span = (m.start(1), m.end(1))
                if span in seen_rgb_spans:
                    continue
                seen_rgb_spans.add(span)
                color_val = m.group(1)
                line_no = cleaned[:m.start(1)].count("\n") + 1
                rgb_hsl_hits += 1
                violations.append({
                    "rule": "hardcoded-rgb-hsl",
                    "severity": "error",
                    "detail": f"Hardcoded color literal {color_val} found; use OKLCH :root tokens.",
                    "location": f"{rel}:{line_no}",
                })

        # 2. Motion & focus tracking
        if MOTION_RE.search(cleaned):
            has_motion = True
        if REDUCED_MOTION_RE.search(cleaned):
            has_reduced_motion = True
        if ext == ".css" or "className=" in cleaned or "class=" in cleaned:
            has_css_or_tw = True
        if FOCUS_VISIBLE_RE.search(cleaned):
            has_focus_visible = True

        # 3. Accessibility checks in markup / JSX
        if ext in {".html", ".tsx", ".jsx"}:
            for m in IMG_TAG_RE.finditer(cleaned):
                attrs = m.group(1)
                if not ALT_ATTR_RE.search(attrs):
                    line_no = cleaned[:m.start()].count("\n") + 1
                    a11y_hits += 1
                    violations.append({
                        "rule": "img-missing-alt",
                        "severity": "error",
                        "detail": "<img> element missing alt attribute.",
                        "location": f"{rel}:{line_no}",
                    })

            for m in BUTTON_LINK_RE.finditer(cleaned):
                has_interactive = True
                tag, attrs, inner = m.group(1).lower(), m.group(2), m.group(3)
                # Strip nested JSX/HTML tags to check visible text; keep JSX expressions {label}
                stripped_inner = re.sub(r"<[^>]+>", "", inner).strip()
                if not stripped_inner and not ARIA_LABEL_RE.search(attrs):
                    line_no = cleaned[:m.start()].count("\n") + 1
                    a11y_hits += 1
                    violations.append({
                        "rule": "interactive-missing-name",
                        "severity": "error",
                        "detail": f"<{tag}> has no visible text or aria-label/aria-labelledby/title.",
                        "location": f"{rel}:{line_no}",
                    })

            label_fors = set(LABEL_FOR_RE.findall(cleaned))
            wrapped_text = "\n".join(WRAPPING_LABEL_RE.findall(cleaned))
            for m in INPUT_TAG_RE.finditer(cleaned):
                has_interactive = True
                tag, attrs = m.group(1).lower(), m.group(2)
                type_m = re.search(r"\btype\s*=\s*['\"]([^'\"]+)['\"]", attrs, re.IGNORECASE)
                if type_m and type_m.group(1).lower() in {"hidden", "submit", "button", "reset"}:
                    continue
                if ARIA_LABEL_RE.search(attrs):
                    continue
                id_m = re.search(r"\bid\s*=\s*['\"]([^'\"]+)['\"]", attrs, re.IGNORECASE)
                if id_m and id_m.group(1) in label_fors:
                    continue
                if m.group(0) in wrapped_text:
                    continue
                line_no = cleaned[:m.start()].count("\n") + 1
                a11y_hits += 1
                violations.append({
                    "rule": "input-missing-label",
                    "severity": "error",
                    "detail": f"<{tag}> missing associated <label>, aria-label, or aria-labelledby.",
                    "location": f"{rel}:{line_no}",
                })

            # Non-semantic clickable <div onClick> / <span onClick>
            for tag, attrs, start_idx in _iter_open_tags(cleaned, {"div", "span"}):
                if not re.search(r"\bonClick\s*=", attrs, re.IGNORECASE):
                    continue
                has_interactive = True
                missing_parts: list[str] = []
                if not INTERACTIVE_ROLE_RE.search(attrs):
                    missing_parts.append('role="button"')
                if not TABINDEX_RE.search(attrs):
                    missing_parts.append("tabIndex")
                if not KEY_HANDLER_RE.search(attrs):
                    missing_parts.append("keyboard handler (onKeyDown/onKeyUp)")
                if missing_parts:
                    line_no = cleaned[:start_idx].count("\n") + 1
                    a11y_hits += 1
                    violations.append({
                        "rule": "non-semantic-clickable",
                        "severity": "error",
                        "detail": (
                            f"Clickable <{tag} onClick> missing {', '.join(missing_parts)}; "
                            "use native <button> or full ARIA + keyboard semantics."
                        ),
                        "location": f"{rel}:{line_no}",
                    })

            # WCAG 2.2 SC 2.5.8 minimum interactive target size (>= 24x24px)
            for tag, attrs, start_idx in _iter_open_tags(cleaned, {"button", "a", "input"}):
                if tag == "input" and re.search(r"\btype\s*=\s*['\"]hidden['\"]", attrs, re.IGNORECASE):
                    continue
                too_small_reason = None
                for dm in INLINE_DIM_RE.finditer(attrs):
                    raw_num = dm.group(2) or dm.group(3)
                    if raw_num is not None and float(raw_num) < 24.0:
                        too_small_reason = f"{dm.group(1)}={raw_num}px (< 24px)"
                        break
                if too_small_reason is None:
                    for tm in TW_TINY_SIZE_RE.finditer(attrs):
                        if tm.group(1) is not None:
                            if float(tm.group(1)) < 24.0:
                                too_small_reason = f"{tm.group(0)} (< 24px)"
                                break
                        else:
                            too_small_reason = f"Tailwind utility '{tm.group(0)}' (< 24px)"
                            break
                if too_small_reason:
                    line_no = cleaned[:start_idx].count("\n") + 1
                    a11y_hits += 1
                    violations.append({
                        "rule": "wcag-target-size",
                        "severity": "error",
                        "detail": f"<{tag}> interactive target below WCAG 2.2 24x24px minimum ({too_small_reason}).",
                        "location": f"{rel}:{line_no}",
                    })

            # Liquid Glass legibility guard: reject backdrop-blur directly on <p> body text
            for _tag, attrs, start_idx in _iter_open_tags(cleaned, {"p"}):
                if GLASS_BLUR_RE.search(attrs):
                    line_no = cleaned[:start_idx].count("\n") + 1
                    a11y_hits += 1
                    violations.append({
                        "rule": "liquid-glass-body-text",
                        "severity": "error",
                        "detail": "backdrop-blur / frosted glass applied directly to <p> body text; keep long-form copy on opaque/scrimmed surfaces.",
                        "location": f"{rel}:{line_no}",
                    })

        # 4. Next.js 16 static gotchas
        if ext in {".ts", ".tsx", ".js", ".jsx"}:
            if fpath.stem == "middleware" and MIDDLEWARE_EXPORT_RE.search(cleaned):
                nextjs_hits += 1
                violations.append({
                    "rule": "nextjs16-proxy-rename",
                    "severity": "error",
                    "detail": "Next.js 16 replaces middleware.ts with proxy.ts (export function proxy).",
                    "location": rel,
                })
            local_req_shadows = set(
                re.findall(r"\b(?:const|let|var|function)\s+(cookies|headers|draftMode)\b", cleaned)
            )
            for m in SYNC_REQ_API_RE.finditer(cleaned):
                if m.group(1) in local_req_shadows:
                    continue
                # Check same line for await or import statement
                line_start = cleaned.rfind("\n", 0, m.start()) + 1
                line_end = cleaned.find("\n", m.end())
                if line_end == -1:
                    line_end = len(cleaned)
                line_txt = cleaned[line_start:line_end]
                if "import " in line_txt or AWAIT_REQ_API_RE.search(line_txt):
                    continue
                line_no = cleaned[:m.start()].count("\n") + 1
                nextjs_hits += 1
                violations.append({
                    "rule": "nextjs16-async-request-api",
                    "severity": "error",
                    "detail": f"Synchronous call '{m.group(0)}' detected; Next.js 16 requires await.",
                    "location": f"{rel}:{line_no}",
                })

    if has_motion and not has_reduced_motion:
        violations.append({
            "rule": "missing-reduced-motion",
            "severity": "error",
            "detail": "Animations/transitions defined without any prefers-reduced-motion rule.",
            "location": str(static_dir),
        })

    if has_interactive and has_css_or_tw and not has_focus_visible:
        violations.append({
            "rule": "missing-focus-visible",
            "severity": "warning",
            "detail": "Interactive controls found without any :focus-visible styling rule.",
            "location": str(static_dir),
        })

    checks = {
        "files_scanned": len(files),
        "hardcoded_hex_count": hex_hits,
        "hardcoded_rgb_hsl_count": rgb_hsl_hits,
        "hardcoded_color_count": hex_hits + rgb_hsl_hits,
        "a11y_errors": a11y_hits,
        "nextjs16_errors": nextjs_hits,
        "has_motion": has_motion,
        "prefers_reduced_motion": has_reduced_motion,
        "focus_visible_present": (not has_interactive) or has_focus_visible,
    }
    return checks, violations


DOM_AUDIT_JS = r"""
async (contrastMode) => {
  const minNormal = contrastMode === 'aaa' ? 7.0 : 4.5;
  const minLarge = contrastMode === 'aaa' ? 4.5 : 3.0;

  // Wait for fonts to finish loading
  if (document.fonts && document.fonts.ready) {
    try { await document.fonts.ready; } catch (_) {}
  }

  const failedFonts = [];
  if (document.fonts) {
    for (const f of document.fonts) {
      if (f.status === 'error') {
        failedFonts.push(`${f.family} (${f.weight} ${f.style})`);
      }
    }
  }

  const overflowPx = Math.max(0, Math.round(document.documentElement.scrollWidth - window.innerWidth));

  // Broken images
  const brokenImages = [];
  for (const img of document.querySelectorAll('img')) {
    if (img.complete && img.naturalWidth === 0) {
      brokenImages.push(img.getAttribute('src') || img.alt || '<img without src>');
    }
  }

  // Clipped or overlapping fixed/sticky headers
  const headerIssues = [];
  const headers = Array.from(document.querySelectorAll('header, nav'));
  for (const hdr of headers) {
    const cs = getComputedStyle(hdr);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const rect = hdr.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) continue;
    if (rect.right > window.innerWidth + 1 || rect.left < -1 || hdr.scrollWidth > hdr.clientWidth + 2) {
      headerIssues.push(`Header/nav horizontal clip (${hdr.tagName.toLowerCase()}): scrollWidth=${hdr.scrollWidth}, clientWidth=${hdr.clientWidth}`);
    }
    if (cs.position === 'fixed' || cs.position === 'sticky') {
      const mainTargets = document.querySelectorAll('main h1, main h2, main p, main button, main a');
      for (const t of mainTargets) {
        if (hdr.contains(t)) continue;
        const tr = t.getBoundingClientRect();
        if (tr.width === 0 || tr.height === 0) continue;
        const horizOverlap = tr.left < rect.right - 2 && tr.right > rect.left + 2;
        const vertOverlap = tr.top < rect.bottom - 2 && tr.bottom > rect.top + 2;
        if (horizOverlap && vertOverlap && window.scrollY === 0) {
          headerIssues.push(`Fixed/sticky header overlaps '${(t.textContent || '').trim().slice(0, 40)}' at scrollY=0`);
          break;
        }
      }
    }
  }

  // CSS Color 4 parser + ancestor alpha-compositing
  const canvas = document.createElement('canvas');
  canvas.width = 1;
  canvas.height = 1;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });

  function clamp255(v) { return Math.max(0, Math.min(255, v)); }
  function linToSrgb(c) {
    c = Math.max(0, Math.min(1, c));
    return c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055;
  }

  function parseCssColor(str) {
    if (!str || str === 'transparent' || str === 'none') return [0, 0, 0, 0];
    const s = str.trim();

    let m = s.match(/^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:\s*[,\/]\s*([\d.%]+))?\s*\)$/i);
    if (m) {
      let a = 1;
      if (m[4] !== undefined) {
        a = m[4].endsWith('%') ? parseFloat(m[4]) / 100 : parseFloat(m[4]);
      }
      return [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3]), Math.max(0, Math.min(1, a))];
    }

    m = s.match(/^color\(\s*srgb\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)(?:\s*\/\s*([\d.%]+))?\s*\)$/i);
    if (m) {
      let a = 1;
      if (m[4] !== undefined) {
        a = m[4].endsWith('%') ? parseFloat(m[4]) / 100 : parseFloat(m[4]);
      }
      return [
        clamp255(parseFloat(m[1]) * 255),
        clamp255(parseFloat(m[2]) * 255),
        clamp255(parseFloat(m[3]) * 255),
        Math.max(0, Math.min(1, a))
      ];
    }

    m = s.match(/^oklch\(\s*([\d.%]+|none)\s+([\d.%]+|none)\s+([\d.+-]+|none)(deg|rad|turn|grad)?(?:\s*\/\s*([\d.%]+))?\s*\)$/i);
    if (m) {
      const L = m[1] === 'none' ? 0 : (m[1].endsWith('%') ? parseFloat(m[1]) / 100 : parseFloat(m[1]));
      const C = m[2] === 'none' ? 0 : (m[2].endsWith('%') ? (parseFloat(m[2]) / 100) * 0.4 : parseFloat(m[2]));
      const rawH = m[3] === 'none' ? 0 : parseFloat(m[3]);
      const hUnit = (m[4] || 'deg').toLowerCase();
      let H = rawH * Math.PI / 180;
      if (hUnit === 'rad') H = rawH;
      else if (hUnit === 'turn') H = rawH * 2 * Math.PI;
      else if (hUnit === 'grad') H = rawH * Math.PI / 200;
      let a = 1;
      if (m[5] !== undefined) {
        a = m[5].endsWith('%') ? parseFloat(m[5]) / 100 : parseFloat(m[5]);
      }
      const oa = C * Math.cos(H);
      const ob = C * Math.sin(H);
      const l_ = L + 0.3963377774 * oa + 0.2158037573 * ob;
      const m_ = L - 0.1055613458 * oa - 0.0638541728 * ob;
      const s_ = L - 0.0894841775 * oa - 1.2914855480 * ob;
      const l = l_ * l_ * l_;
      const mm = m_ * m_ * m_;
      const ss = s_ * s_ * s_;
      const rLin = 4.0767416621 * l - 3.3077115913 * mm + 0.2309699292 * ss;
      const gLin = -1.2684380046 * l + 2.6097574011 * mm - 0.3413193965 * ss;
      const bLin = -0.0041960863 * l - 0.7034186147 * mm + 1.7076147010 * ss;
      return [
        linToSrgb(rLin) * 255,
        linToSrgb(gLin) * 255,
        linToSrgb(bLin) * 255,
        Math.max(0, Math.min(1, a))
      ];
    }

    if (ctx) {
      ctx.clearRect(0, 0, 1, 1);
      ctx.fillStyle = '#000000';
      ctx.fillStyle = s;
      ctx.fillRect(0, 0, 1, 1);
      const d = ctx.getImageData(0, 0, 1, 1).data;
      return [d[0], d[1], d[2], d[3] / 255];
    }
    return [0, 0, 0, 0];
  }

  function extractGradientColor(bgImg) {
    if (!bgImg || bgImg === 'none') return null;
    const m = bgImg.match(/(?:oklch|rgba?|color)\([^)]+\)/i);
    return m ? parseCssColor(m[0]) : null;
  }

  function composite(fg, bg) {
    const a = fg[3];
    if (a <= 0) return bg;
    if (a >= 1) return [fg[0], fg[1], fg[2], 1];
    return [
      fg[0] * a + bg[0] * (1 - a),
      fg[1] * a + bg[1] * (1 - a),
      fg[2] * a + bg[2] * (1 - a),
      1
    ];
  }

  function relLuminance(rgb) {
    const vals = [rgb[0], rgb[1], rgb[2]].map((v) => {
      const c = v / 255;
      return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2];
  }

  function contrastRatio(rgb1, rgb2) {
    const l1 = relLuminance(rgb1);
    const l2 = relLuminance(rgb2);
    const hi = Math.max(l1, l2);
    const lo = Math.min(l1, l2);
    return (hi + 0.05) / (lo + 0.05);
  }

  function effectiveBgFor(el) {
    const chain = [];
    let cur = el;
    while (cur && cur.nodeType === 1) {
      chain.push(cur);
      cur = cur.parentElement;
    }
    chain.reverse();
    let acc = [255, 255, 255, 1];
    for (const node of chain) {
      const cs = getComputedStyle(node);
      const op = parseFloat(cs.opacity || '1');
      let layer = parseCssColor(cs.backgroundColor);
      if (layer[3] <= 0 && cs.backgroundImage && cs.backgroundImage !== 'none') {
        const g = extractGradientColor(cs.backgroundImage);
        if (g) layer = g;
      }
      if (layer[3] > 0) {
        layer = [layer[0], layer[1], layer[2], layer[3] * op];
        acc = composite(layer, acc);
      }
    }
    return acc;
  }

  const contrastFailures = [];
  let contrastChecked = 0;
  const walker = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT);
  const seenEls = new Set();
  let node;
  while ((node = walker.nextNode())) {
    if (!node.nodeValue || !node.nodeValue.trim()) continue;
    const el = node.parentElement;
    if (!el || seenEls.has(el)) continue;
    seenEls.add(el);
    const tag = el.tagName.toLowerCase();
    if (tag === 'script' || tag === 'style' || tag === 'noscript' || tag === 'svg') continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) continue;
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) continue;

    // Skip elements using background-clip: text (gradient text)
    if (cs.webkitBackgroundClip === 'text' || cs.backgroundClip === 'text') continue;

    const bg = effectiveBgFor(el);
    const rawFg = parseCssColor(cs.color);
    const elOpacity = parseFloat(cs.opacity || '1');
    const fg = composite([rawFg[0], rawFg[1], rawFg[2], rawFg[3] * elOpacity], bg);

    const fontSize = parseFloat(cs.fontSize || '16');
    const fontWeight = parseInt(cs.fontWeight || '400', 10) || 400;
    const isLarge = fontSize >= 24 || (fontSize >= 18.66 && fontWeight >= 700);
    const req = isLarge ? minLarge : minNormal;
    const ratio = contrastRatio(fg, bg);
    contrastChecked += 1;
    if (ratio < req) {
      contrastFailures.push({
        text: node.nodeValue.trim().slice(0, 40),
        ratio: Number(ratio.toFixed(2)),
        required: req,
        tag,
        className: (el.className && typeof el.className === 'string') ? el.className.slice(0, 60) : ''
      });
    }
  }

  // WCAG 2.2 SC 2.5.8 minimum target size (>= 24x24px) for non-inline controls
  const targetSizeIssues = [];
  const controls = document.querySelectorAll('button, [role="button"], [role="switch"], input:not([type="hidden"]), a[href]');
  for (const ctrl of controls) {
    const cs = getComputedStyle(ctrl);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) continue;
    const tag = ctrl.tagName.toLowerCase();
    // WCAG 2.2 SC 2.5.8 exempts inline links within a sentence/block of text
    if (tag === 'a' && ctrl.closest('p, li')) continue;
    const r = ctrl.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    if (r.width < 23.5 || r.height < 23.5) {
      targetSizeIssues.push({
        tag,
        width: Math.round(r.width),
        height: Math.round(r.height),
        label: (ctrl.getAttribute('aria-label') || ctrl.textContent || '').trim().slice(0, 32)
      });
    }
  }

  // Liquid Glass behind body <p> text check
  const glassBodyIssues = [];
  for (const p of document.querySelectorAll('p')) {
    const cs = getComputedStyle(p);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const bf = cs.backdropFilter || cs.webkitBackdropFilter || 'none';
    if (bf !== 'none' && /blur\(/i.test(bf)) {
      glassBodyIssues.push((p.textContent || '').trim().slice(0, 40));
    }
  }

  return {
    overflowPx,
    headerIssues,
    brokenImages,
    failedFonts,
    contrastChecked,
    contrastFailures,
    targetSizeIssues,
    glassBodyIssues
  };
}
"""


def run_url_audit(url: str, contrast_mode: str, out_dir: Path | None) -> tuple[dict, list[dict], list[str], int | None]:
    """Run Playwright Chromium checks across 1440x900 and 390x844 viewports.
    Returns (checks, violations, artifacts, fatal_exit_code_or_None).
    """
    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:
        return (
            {"error": f"Playwright not available: {exc}"},
            [{"rule": "playwright-unavailable", "severity": "error", "detail": str(exc), "location": url}],
            [],
            2,
        )

    violations: list[dict] = []
    artifacts: list[str] = []
    viewport_results: dict[str, dict] = {}
    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                for label, width, height in viewports:
                    context = browser.new_context(viewport={"width": width, "height": height})
                    page = context.new_page()

                    console_errors: list[str] = []
                    page_errors: list[str] = []
                    failed_responses: list[str] = []

                    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                    page.on("pageerror", lambda err: page_errors.append(str(err)))
                    page.on(
                        "response",
                        lambda resp: failed_responses.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None,
                    )

                    page.goto(url, wait_until="load", timeout=20000)
                    page.wait_for_timeout(150)

                    res = page.evaluate(DOM_AUDIT_JS, contrast_mode)

                    if out_dir is not None:
                        shot_path = out_dir / f"{label}.png"
                        page.screenshot(path=str(shot_path))
                        artifacts.append(str(shot_path))

                    viewport_results[label] = {
                        "width": width,
                        "height": height,
                        "overflow_px": res["overflowPx"],
                        "broken_images": len(res["brokenImages"]),
                        "failed_fonts": len(res["failedFonts"]),
                        "contrast_checked": res["contrastChecked"],
                        "contrast_failures": len(res["contrastFailures"]),
                        "target_size_failures": len(res.get("targetSizeIssues", [])),
                        "glass_body_failures": len(res.get("glassBodyIssues", [])),
                        "console_errors": len(console_errors),
                        "page_errors": len(page_errors),
                        "failed_responses": len(failed_responses),
                    }

                    if res["overflowPx"] > 0:
                        violations.append({
                            "rule": "horizontal-overflow",
                            "severity": "error",
                            "detail": f"Horizontal overflow of {res['overflowPx']}px at {width}x{height}.",
                            "location": f"{url} ({label})",
                        })

                    for issue in res["headerIssues"]:
                        violations.append({
                            "rule": "header-clip-or-overlap",
                            "severity": "error",
                            "detail": issue,
                            "location": f"{url} ({label})",
                        })

                    for src in res["brokenImages"]:
                        violations.append({
                            "rule": "broken-image",
                            "severity": "error",
                            "detail": f"Broken image (naturalWidth === 0): {src}",
                            "location": f"{url} ({label})",
                        })

                    for font_err in res["failedFonts"]:
                        violations.append({
                            "rule": "font-load-error",
                            "severity": "error",
                            "detail": f"Font failed to load: {font_err}",
                            "location": f"{url} ({label})",
                        })

                    for cf in res["contrastFailures"]:
                        violations.append({
                            "rule": "wcag-contrast",
                            "severity": "error",
                            "detail": (
                                f"Text '{cf['text']}' on <{cf['tag']}> has contrast {cf['ratio']}:1 "
                                f"(requires >= {cf['required']}:1 under {contrast_mode.upper()})."
                            ),
                            "location": f"{url} ({label})",
                        })

                    for ts in res.get("targetSizeIssues", []):
                        violations.append({
                            "rule": "wcag-target-size",
                            "severity": "error",
                            "detail": (
                                f"<{ts['tag']}> '{ts['label']}' measured {ts['width']}x{ts['height']}px "
                                "(requires >= 24x24px under WCAG 2.2 SC 2.5.8)."
                            ),
                            "location": f"{url} ({label})",
                        })

                    for gb in res.get("glassBodyIssues", []):
                        violations.append({
                            "rule": "liquid-glass-body-text",
                            "severity": "error",
                            "detail": f"<p> body text '{gb}' uses backdrop-filter blur directly behind prose.",
                            "location": f"{url} ({label})",
                        })

                    for err in console_errors:
                        violations.append({
                            "rule": "console-error",
                            "severity": "error",
                            "detail": err,
                            "location": f"{url} ({label})",
                        })

                    for err in page_errors:
                        violations.append({
                            "rule": "page-error",
                            "severity": "error",
                            "detail": err,
                            "location": f"{url} ({label})",
                        })

                    for resp in failed_responses:
                        violations.append({
                            "rule": "failed-local-response",
                            "severity": "error",
                            "detail": resp,
                            "location": f"{url} ({label})",
                        })

                    context.close()
            finally:
                browser.close()
    except Exception as exc:
        return (
            {"error": f"URL audit failed to execute: {exc}"},
            [{"rule": "url-audit-runtime-error", "severity": "error", "detail": str(exc), "location": url}],
            artifacts,
            2,
        )

    return {"viewports": viewport_results}, violations, artifacts, None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Visual & static audit gate for poise-ui.")
    parser.add_argument("--url", help="Loopback http:// or file:// URL to audit in Playwright Chromium")
    parser.add_argument("--static-dir", help="Source directory to run static token/a11y/Next.js 16 checks on")
    parser.add_argument("--out-dir", help="Optional directory to write desktop.png and mobile.png screenshots")
    parser.add_argument("--contrast-mode", choices=["aa", "aaa"], default="aa", help="WCAG contrast threshold")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    args = parser.parse_args(argv)

    modes: list[str] = []
    checks: dict = {}
    violations: list[dict] = []
    artifacts: list[str] = []

    def emit(status: str, exit_code: int) -> int:
        err_count = sum(1 for v in violations if v["severity"] == "error")
        warn_count = sum(1 for v in violations if v["severity"] == "warning")
        payload = {
            "status": status,
            "mode": modes,
            "summary": {"errors": err_count, "warnings": warn_count},
            "checks": checks,
            "violations": violations,
            "artifacts": artifacts,
        }
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"[{status}] visual_audit modes={modes or ['none']} errors={err_count} warnings={warn_count}")
            for v in violations:
                print(f"  - [{v['severity'].upper()}] {v['rule']} ({v['location']}): {v['detail']}")
        return exit_code

    if not args.url and not args.static_dir:
        violations.append({
            "rule": "cli-args",
            "severity": "error",
            "detail": "Must provide at least one of --url or --static-dir.",
            "location": "cli",
        })
        return emit("FAIL", 2)

    if args.url:
        ok, msg = validate_local_url(args.url)
        if not ok:
            violations.append({
                "rule": "url-security-gate",
                "severity": "error",
                "detail": msg,
                "location": args.url,
            })
            return emit("FAIL", 2)

    if args.static_dir:
        sdir = Path(args.static_dir)
        if not sdir.is_dir():
            violations.append({
                "rule": "invalid-static-dir",
                "severity": "error",
                "detail": f"Static directory does not exist: {args.static_dir}",
                "location": args.static_dir,
            })
            return emit("FAIL", 2)
        modes.append("static")
        s_checks, s_viols = run_static_audit(sdir)
        checks["static"] = s_checks
        violations.extend(s_viols)

    if args.url:
        modes.append("url")
        out_dir = Path(args.out_dir) if args.out_dir else None
        u_checks, u_viols, u_artifacts, fatal_code = run_url_audit(args.url, args.contrast_mode, out_dir)
        checks["url"] = u_checks
        violations.extend(u_viols)
        artifacts.extend(u_artifacts)
        if fatal_code is not None:
            return emit("FAIL", fatal_code)

    has_errors = any(v["severity"] == "error" for v in violations)
    return emit("FAIL" if has_errors else "PASS", 1 if has_errors else 0)


if __name__ == "__main__":
    sys.exit(main())
