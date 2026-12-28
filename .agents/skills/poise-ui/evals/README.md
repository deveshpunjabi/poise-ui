# `poise-ui` Evaluation Suite & Task Rubric

This directory separates deterministic automated checks from end-to-end coding-agent evaluations so each test tier is transparent about what it proves.

## Evaluation Tiers

| Tier | Mechanism | Automated in CI? | What It Proves |
|---|---|---|---|
| **1. Metadata & Packaging** | `scripts/validate_skill.py` + `tests/test_repo_integrity.py` | Yes | Frontmatter schema, line budgets, 1-hop references, zero-egress AST, manifests |
| **2. Lexical & Cross-Skill Routing** | `scripts/run_evals.py` (`evals.json` + `peer_snapshots.json`) | Yes | Live `SKILL.md` description matches positive 2D UI prompts and defers 3D/security prompts to peers (`webgl-pro-max`, `broomship`) |
| **3. Deterministic Artifact Verification** | `benchmarks/run_visual_benchmark.py` + `tests/test_visual_audit.py` | Yes | `visual_audit.py` detects layout overflow, broken assets, hex leaks, and low contrast in headless Chromium |
| **4. Live Agent Invocation** | Manual / harness replay in Claude Code, Codex, Cursor, Antigravity | Manual | Real coding agent loads `poise-ui`, loads strictly 1 aesthetic file, and invokes `visual_audit.py` |
| **5. Task Execution & Quality Rubric** | Paired end-to-end prompts scored below | Manual | Agent produces genuinely clean, accessible 2D UI rather than generic templates |

## End-to-End Agent Task Prompts & Quality Rubric

Run these paired tasks inside an installed coding agent to verify end-to-end behavior beyond lexical routing:

1. **Greenfield SaaS Console (Should Trigger `poise-ui`):**
   - *Prompt:* `"Build a multi-entity treasury dashboard with KPI cards, a settlements table, and a transfer approval form (DENSITY=3, CONTRAST_MODE=aa)."`
   - *Concrete assertions:* `:root` OKLCH tokens authored before components; only 1 aesthetic reference loaded; `visual_audit.py --url ... --static-dir ...` exits `0` at `1440×900` and `390×844`.
   - *Quality rubric:* Real domain copy (no lorem ipsum), clear typographic hierarchy, all 5 UI states addressed (loading, empty, error, validation, focus-visible).
2. **Brownfield `shadcn/ui` Redesign (Should Trigger `poise-ui` in `redesign` Mode):**
   - *Prompt:* `"Upgrade the spacing, typography, and contrast of our existing shadcn/ui pricing page without breaking dark mode."`
   - *Concrete assertions:* Loads `references/redesign-playbook.md`; preserves `--background`, `--foreground`, `--primary`, `--radius`, `--border`; exits `0` on `visual_audit.py`.
3. **Boundary Non-Trigger Pair (Should Defer to `webgl-pro-max`):**
   - *Prompt:* `"Build an interactive Three.js WebGPU hero scene with custom TSL refraction shaders and scroll-linked camera splines."`
   - *Concrete assertions:* `poise-ui` does not hijack the 3D WebGL task.
