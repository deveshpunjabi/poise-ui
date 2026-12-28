# poise-ui

`poise-ui` is a calibrated 2D frontend design system and browser verification skill for coding agents. It replaces generic AI layouts with OKLCH color tokens, complete UI states, WCAG 2.2 accessibility checks, and a fail-closed static plus headless Chromium audit gate across desktop (`1440x900`) and mobile (`390x844`) viewports.

## Table of Contents

- [How it works](#how-it-works)
- [Installation](#installation)
- [The Basic Workflow](#the-basic-workflow)
- [Benchmarks & Proof](#benchmarks--proof)
- [What's Inside](#whats-inside)
- [Philosophy](#philosophy)
- [Changelog](#changelog)
- [Updating](#updating)
- [License](#license)

## How it works

Coding agents frequently emit hardcoded `#hex`/`rgb()`/`hsl()` colors, click-only `<div>` buttons, missing reduced-motion guards, mobile horizontal overflow, and low-contrast muted text. `poise-ui` pairs a compact 90-line `SKILL.md` decision router with conditional 1-level aesthetic references and an automated `visual_audit.py` gate.

The skill sets three explicit dials before editing code (`DENSITY`, `MOTION_BUDGET`, `CONTRAST_MODE`), selects one operating mode (`build`, `redesign`, or `audit`), loads strictly one matching aesthetic token sheet, and requires `visual_audit.py` to exit `0` before the agent finishes.

Static checks run on Python 3.10+ stdlib only with zero network egress. Live `--url` browser checks require optional Playwright Chromium and restrict targets strictly to loopback hosts (`127.0.0.1`, `localhost`, `[::1]`) or local `file://` paths.

## Installation

### Universal CLI (`skills.sh`)

```bash
npx skills add deveshpunjabi/poise-ui
```

### Claude Code Plugin

```bash
/plugin marketplace add deveshpunjabi/poise-ui
/plugin install poise-ui@poise-ui-marketplace
```

### Antigravity, Codex, Cursor, and Gemini CLI

- **Antigravity:** Copy `.agents/skills/poise-ui` into your workspace `.agents/skills/` directory or install via `npx skills add deveshpunjabi/poise-ui`.
- **OpenAI Codex:** Local marketplace metadata lives in [`.agents/plugins/marketplace.json`](.agents/plugins/marketplace.json), plugin metadata in [`.codex-plugin/plugin.json`](.codex-plugin/plugin.json), and skill metadata in [`.agents/skills/poise-ui/agents/openai.yaml`](.agents/skills/poise-ui/agents/openai.yaml).
- **Cursor:** Plugin metadata lives in [`.cursor-plugin/plugin.json`](.cursor-plugin/plugin.json).
- **Gemini CLI:** Extension manifest lives at [`gemini-extension.json`](gemini-extension.json).

### Offline Copy-Only Installers

```bash
# macOS / Linux
./install.sh --dry-run
./install.sh

# Windows PowerShell
powershell -ExecutionPolicy Bypass -File .\install.ps1 --dry-run
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Optional Chromium setup for live `--url` viewport and contrast verification:

```bash
pip install playwright
python -m playwright install chromium
```

## The Basic Workflow

1. **Greenfield (`build`):** Set dials, author `:root` OKLCH tokens, load one aesthetic sheet under `.agents/skills/poise-ui/references/aesthetics/`, implement all 5 UI states (loading skeleton, empty state, error boundary, labeled form validation, `:focus-visible`), and run `visual_audit.py`.
2. **Brownfield (`redesign`):** Load [`.agents/skills/poise-ui/references/redesign-playbook.md`](.agents/skills/poise-ui/references/redesign-playbook.md) to preserve existing `shadcn/ui` or Tailwind v3/v4 token contracts before modifying styles.
3. **Verification (`audit`):** Run static and live browser checks until `errors == 0`:

```bash
python .agents/skills/poise-ui/scripts/visual_audit.py \
  --static-dir ./src \
  --url http://127.0.0.1:3000 \
  --out-dir .poise-ui/artifacts \
  --contrast-mode aa \
  --json
```

## Benchmarks & Proof

The comparison below is a **deterministic fixture benchmark** ([`benchmarks/run_visual_benchmark.py`](benchmarks/run_visual_benchmark.py)) executed in headless Chromium (`1440x900` and `390x844`) against hand-authored baseline and treatment HTML fixtures ([`benchmarks/fixtures/`](benchmarks/fixtures/)) and committed in [`benchmarks/results.json`](benchmarks/results.json). It is a reproducible regression fixture suite, not an unassisted live LLM A/B study.

### Before (Baseline Fixture — `FAIL`, 31 errors, 1 warning)

![Baseline fixture desktop capture failing overflow, contrast, broken image, and target-size checks](benchmarks/screenshots/baseline/desktop.png)

### After (Treatment Fixture — `PASS`, 0 errors, 0 warnings)

![Treatment fixture desktop capture at 1440x900 passing visual_audit.py with 0 errors](benchmarks/screenshots/with_skill/desktop.png)

![Treatment fixture mobile capture at 390x844 passing with 0px horizontal overflow](benchmarks/screenshots/with_skill/mobile.png)

| Deterministic Fixture Metric | Baseline Fixture | Treatment Fixture (`poise-ui` v1.0.0) | Gate |
|---|---|---|---|
| `visual_audit.py` status | `FAIL` (`exit 1`) | `PASS` (`exit 0`) | `exit 0` |
| Total errors / warnings | `31` errors, `1` warning | `0` errors, `0` warnings | `0` |
| Rules triggered | `15` rules (`broken-image`, `console-error`, `failed-local-response`, `hardcoded-hex`, `hardcoded-rgb-hsl`, `horizontal-overflow`, `img-missing-alt`, `input-missing-label`, `interactive-missing-name`, `liquid-glass-body-text`, `missing-focus-visible`, `missing-reduced-motion`, `non-semantic-clickable`, `wcag-contrast`, `wcag-target-size`) | `0` (`[]`) | `[]` |
| Description-driven trigger routing (`run_evals.py`) | Uncalibrated | `6 / 6` positive, `6 / 6` negative | `100%` |
| `SKILL.md` size and aesthetics | Unbounded | `90` lines, `190` chars, `6` OKLCH aesthetics (`>= 4.5:1` AA) | `<= 280` lines |

See [`benchmarks/README.md`](benchmarks/README.md) for reproduction commands.

## What's Inside

- [`.agents/skills/poise-ui/SKILL.md`](.agents/skills/poise-ui/SKILL.md) — 90-line decision router, control dials, anti-slop rules, and verification gate.
- [`.agents/skills/poise-ui/scripts/visual_audit.py`](.agents/skills/poise-ui/scripts/visual_audit.py) — Static `#hex`/`rgb()`/`hsl()`, JSX/MX clickable-element, WCAG 2.2 `24x24px` target-size, Liquid Glass body-text, `prefers-reduced-motion`, and Next.js 16 scanner plus Playwright Chromium `1440x900`/`390x844` DOM and composited contrast auditor.
- [`.agents/skills/poise-ui/references/aesthetics/`](.agents/skills/poise-ui/references/aesthetics/) — Six 1-level OKLCH aesthetic token sheets (`ai-minimalism.md`, `technical-mono.md`, `neo-brutalism.md`, `organic.md`, `digital-naturalism.md`, `cinematic.md`).
- [`.agents/skills/poise-ui/references/ui-blocks-and-motion.md`](.agents/skills/poise-ui/references/ui-blocks-and-motion.md) — Collapsible app shells, live micro-demo bento grids, CSS motion choreography, and 2D-over-3D layering.
- [`.agents/skills/poise-ui/references/redesign-playbook.md`](.agents/skills/poise-ui/references/redesign-playbook.md) — Brownfield `shadcn/ui` and Tailwind v3/v4 token preservation workflow.
- [`.agents/skills/poise-ui/references/gotchas.md`](.agents/skills/poise-ui/references/gotchas.md) — Next.js 16 async request APIs, `proxy.ts`, Biome 2.x, Tailwind v4 `@theme inline`, and `@starting-style`.
- [`.agents/skills/poise-ui/scripts/validate_skill.py`](.agents/skills/poise-ui/scripts/validate_skill.py) and [`run_evals.py`](.agents/skills/poise-ui/scripts/run_evals.py) — Schema, link, zero-egress AST, and cross-skill trigger routing gates.
- [`SECURITY.md`](SECURITY.md) — Loopback-only audit boundaries and security policy.

## Philosophy

- **Measure rendered pixels, not intentions.** Automated checks catch overflow, broken assets, undersized `24x24px` controls, and contrast failures across desktop and mobile viewports.
- **Load only one aesthetic.** Progressive disclosure keeps `SKILL.md` compact so tokens from five unused styles never pollute the model context.
- **Protect brownfield design systems.** Existing `shadcn/ui` and Tailwind token contracts are audited before mutation rather than overwritten.
- **Be exact about accessibility scope.** Automated checks verify selected DOM, target-size, and fixed-viewport composited contrast rules; they complement rather than replace screen-reader and manual WCAG testing.

## Changelog

See [`CHANGELOG.md`](CHANGELOG.md) for the `v1.0.0` release notes.

## Updating

```bash
# Via skills.sh CLI
npx skills add deveshpunjabi/poise-ui

# Via git clone
git pull origin main
```

## License

MIT License. See [`LICENSE`](LICENSE).
