# Security Policy

## Zero-Egress Guarantee

All bundled scripts in `poise-ui` (`scripts/validate_skill.py`, `scripts/run_evals.py`, `scripts/visual_audit.py`) use Python's standard library (plus optional Playwright restricted to loopback URLs) with **zero outbound network egress**, **zero telemetry**, and **zero `eval`/`exec`/`shell=True`** calls. Every push runs an automated AST zero-egress and Unicode/HTML-comment cleanliness check in CI.

## Reporting a Vulnerability

Report suspected security issues privately via GitHub Security Advisories at `https://github.com/deveshpunjabi/poise-ui/security/advisories` before public disclosure.
