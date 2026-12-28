---
name: poise-ui
description: "Use when building or redesigning 2D web UI, landing pages, portfolios, dashboards, OKLCH/Tailwind v4 tokens, or WCAG audits. Do NOT use for: 3D WebGL (webgl-pro-max) or PR hooks (broomship)."
license: MIT
compatibility: "Python 3.10+ (stdlib only for static audits); Playwright Chromium optional for live DOM checks."
metadata:
  author: deveshpunjabi
  version: "1.0.0"
  tags:
    - frontend
    - ui-ux
    - oklch
    - tailwind-v4
    - accessibility
---

# Poise UI — Calibrated 2D Frontend Design System

## Purpose

Design, redesign, and verify production 2D web interfaces with OKLCH color tokens, CSS-native motion, complete interactive states, and fail-closed Chromium fixed-viewport DOM and selected accessibility/contrast checks.

## Prerequisites

- Python 3.10+ (standard library only for static source audits and skill validation; zero outbound network calls).
- Optional for live viewport/contrast audits: `pip install playwright && python -m playwright install chromium` plus a local dev server (`http://127.0.0.1:<port>`) or local built HTML file.
- Zero API keys or external telemetry required.

## Instructions

1. **Set control dials** from the prompt (or apply defaults) before writing code:
   - `DENSITY` (`1`–`5`, default `3`): `1` airy editorial whitespace; `3` balanced SaaS; `5` compact data tables.
   - `MOTION_BUDGET` (`0`–`2`, default `1`): `0` static/`prefers-reduced-motion`; `1` CSS transitions + `@starting-style`; `2` `animation-timeline: view()` + `@view-transition`.
   - `CONTRAST_MODE` (`aa` | `aaa`, default `aa`): `aa` (`>=4.5:1` body, `>=3.0:1` large); `aaa` (`>=7.0:1` body, `>=4.5:1` large).
2. **Select one operating mode**:
   - `build` (Greenfield): Author `:root` OKLCH tokens first (and record active tokens/dials in `DESIGN.md` when starting a multi-session app), load strictly one aesthetic file below, implement full UI states, then run `visual_audit.py`.
   - `redesign` (Brownfield): Inspect existing CSS variables and Tailwind config first; load [references/redesign-playbook.md](references/redesign-playbook.md) to protect `--background`, `--foreground`, `--primary`, `--radius`, and `--border` tokens.
   - `audit` (Verification Only): Run `scripts/visual_audit.py` before editing code and report exact failing selectors.
3. **Load strictly one aesthetic reference** (1-hop only; never chain-load across `references/`):
   - AI tools, clean SaaS, minimal productivity -> [references/aesthetics/ai-minimalism.md](references/aesthetics/ai-minimalism.md)
   - Developer tools, CLIs, observability, security UI -> [references/aesthetics/technical-mono.md](references/aesthetics/technical-mono.md)
   - Creative agencies, bold editorial, subculture -> [references/aesthetics/neo-brutalism.md](references/aesthetics/neo-brutalism.md)
   - Health, wellness, climate, human-centered consumer -> [references/aesthetics/organic.md](references/aesthetics/organic.md)
   - Architectural publications, tactile studio commerce, warm stone/paper -> [references/aesthetics/digital-naturalism.md](references/aesthetics/digital-naturalism.md)
   - Marketing launches, video heroes, bento showcases -> [references/aesthetics/cinematic.md](references/aesthetics/cinematic.md)
   - App shells, live micro-demo bento grids, motion choreography & 2D-over-3D layering -> [references/ui-blocks-and-motion.md](references/ui-blocks-and-motion.md)
   - Stack edge cases (Next.js 16, Tailwind v4 `@theme inline`, `@starting-style`) -> [references/gotchas.md](references/gotchas.md)
4. **Enforce anti-AI-slop and architecture rules**:
   - Reject default purple-radial dark glows, uniform 3-card icon walls, hardcoded `#hex`/`rgb()`/`hsl()` colors in components, and placeholder copy (`lorem ipsum`, `Acme Corp`).
   - Ship all 5 UI states on interactive views: geometry-matched loading skeletons (`aria-busy="true"`), empty states with recovery CTA, error boundaries with retry, accessible form validation (`<label>`, `aria-invalid`, `aria-describedby`), and `:focus-visible` outlines (`>=3:1`).
   - Use variable typography (`clamp()`, negative display tracking `-0.02em` to `-0.045em`, `<=65ch` prose width), `4px` spacing rhythm, GPU-only motion wrapped in `@media (prefers-reduced-motion: reduce)`, and alpha-composited WCAG checks on `.liquid-glass` panels.
5. **Run the mandatory fail-closed verification gate** and fix every violation until exit `0`:
   - Zero horizontal overflow at `1440x900` and `390x844`, zero clipped/overlapping fixed headers, zero broken images or font load errors, zero composited contrast failures, zero console/asset errors, and zero static hex/a11y violations.

## Available Scripts

| Script | Purpose | Command |
|---|---|---|
| `scripts/visual_audit.py` | Static token/a11y/Next.js 16 scanner + live Playwright Chromium `1440x900`/`390x844` DOM & WCAG contrast gate | `python .agents/skills/poise-ui/scripts/visual_audit.py --url http://127.0.0.1:3000 --static-dir ./src --contrast-mode aa --json` |
| `scripts/validate_skill.py` | Validates `SKILL.md` frontmatter, 1-level references, Unicode hygiene, and zero-egress Python AST | `python .agents/skills/poise-ui/scripts/validate_skill.py .agents/skills/poise-ui/SKILL.md` |
| `scripts/run_evals.py` | Validates `evals/evals.json` schema and deterministic cross-skill trigger routing | `python .agents/skills/poise-ui/scripts/run_evals.py .agents/skills/poise-ui/evals/evals.json --json` |

## Examples

### Example 1: Greenfield SaaS Dashboard (`DENSITY=4`, `CONTRAST_MODE=aaa`)

```bash
# Audit built app and static source before finishing
python .agents/skills/poise-ui/scripts/visual_audit.py --url http://127.0.0.1:3000 --static-dir ./src --out-dir .poise-ui/artifacts --contrast-mode aaa --json
```

### Example 2: Static Brownfield Redesign Audit (No Dev Server Running)

```bash
python .agents/skills/poise-ui/scripts/visual_audit.py --static-dir ./src --contrast-mode aa --json
```

## Limitations

- Scoped strictly to 2D web interfaces; delegate 3D WebGL/WebGPU scenes and physics to `webgl-pro-max` and security hooks/PR hardening to `broomship`.
- Live viewport checks only audit loopback URLs (`localhost`, `127.0.0.1`, `[::1]`) or local `file://` targets by design; remote public URLs are blocked to preserve zero-egress safety.
- Static scans do not execute JavaScript hydration; run `--url` against a rendered build for full computed WCAG and overflow proof.

## Troubleshooting

| Error | Cause | Solution |
|---|---|---|
| `Playwright not installed` | Live `--url` audit invoked without Chromium runtime | Run `pip install playwright && python -m playwright install chromium`, or run `--static-dir` only |
| `Refusing non-loopback URL` | Non-local `http(s)` URL passed to `--url` | Start a local server on `127.0.0.1` or `localhost` and re-run against the local address |
| `Contrast ratio below threshold` | Translucent glass or muted token fails composited `aa`/`aaa` ratio | Darken/lighten `--fg-muted` or increase surface opacity in `:root` OKLCH tokens, then re-run |
