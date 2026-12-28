# Changelog

## [1.0.0] - 2026-12-28
- Initial release of `poise-ui` (`90`-line `SKILL.md`, `190`-char trigger-bounded description with `metadata:` frontmatter).
- Added calibration dials (`DENSITY`, `MOTION_BUDGET`, `CONTRAST_MODE`), 3 modes (`build`, `redesign`, `audit`), 6 conditional 1-level OKLCH aesthetics (including warm stone/paper `digital-naturalism.md` verified >= 5.8:1 AA), `ui-blocks-and-motion.md`, `redesign-playbook.md`, and `gotchas.md` (Next.js 16, Tailwind v4, Biome 2.x).
- Added `scripts/visual_audit.py` with brace-aware JSX tag scanning, `#hex`/`rgb()`/`hsl()` hardcoded color detection, accurate `prefers_reduced_motion` tracking for CSS/Tailwind/Motion/GSAP, non-semantic clickable `<div onClick>`/`<span onClick>` detection, WCAG 2.2 `24x24px` target-size enforcement, Liquid Glass body-text legibility checks, and live Playwright Chromium `1440x900` / `390x844` DOM and composited contrast audits.
- Added multi-agent manifests (AAIF, Claude Code, OpenAI Codex marketplace & skill `openai.yaml`, Cursor, Gemini CLI), `1280x640` `assets/social-preview.jpg`, deterministic baseline-vs-treatment fixture benchmark (`31` errors -> `0` errors across `15` rules), tiered `evals/` suite with cross-skill `peer_snapshots.json`, copy-only installers, `SECURITY.md`, and `31` pytest checks.
