# Aesthetic: Technical Mono

Use for developer tools, CLIs, observability consoles, API platforms, and security dashboards.

## OKLCH `:root` Tokens

```css
:root {
  --bg:           oklch(8% 0.014 158);
  --surface:      oklch(12% 0.014 158);
  --surface-up:   oklch(16% 0.016 158);
  --fg:           oklch(94% 0.008 130);
  --fg-muted:     oklch(68% 0.012 155);
  --fg-dim:       oklch(60% 0.011 155);
  --primary:      oklch(72% 0.190 155);
  --primary-fg:   oklch(10% 0.015 155);
  --ok:           oklch(72% 0.180 155);
  --warn:         oklch(78% 0.170 80);
  --err:          oklch(64% 0.210 25);
  --border:       oklch(24% 0.016 158);
  --focus-ring:   0 0 0 2px oklch(72% 0.190 155 / 0.6);
  --r-sm:         0.125rem;
  --r:            0.375rem;
  --r-lg:         0.5rem;
  --dur-base:     150ms;
  --ease-out:     cubic-bezier(0.2, 0.8, 0.2, 1);
}
```

## Typography Pairings

| Role | Font Family | Scale / Tracking |
|------|-------------|------------------|
| Display / H1 | `Geist Mono` or `JetBrains Mono` (`wght` 700) | `clamp(2rem, 1rem + 3.2vw, 3.75rem)`, `-0.03em` |
| Body / UI | `Geist Sans` or `Inter` | `0.9375rem`–`1rem`, `line-height: 1.6` |
| Logs / Code / KPIs | `JetBrains Mono` (`font-variant-numeric: tabular-nums`) | `0.8125rem`–`0.875rem`, `line-height: 1.5` |

## Layout & Surface Rules

- **Sharp geometry:** Keep `--r` between `2px` and `6px`; avoid pill cards.
- **Terminal & grid cues:** Use `1px` technical borders, subtle `repeating-linear-gradient` scanline or `1px` dot grids, and solid `--primary` headings instead of multi-stop gradients.
- **Translucent panels:** Keep `.liquid-glass` dark-tinted (`oklch(100% 0 0 / 0.04)`) so monospace text maintains `>= 4.5:1` contrast.
