# Aesthetic: Neo-Brutalism

Use for creative agencies, editorial portfolios, studio launches, and expressive brand sites. Avoid for conservative enterprise fintech or clinical workflows.

## OKLCH `:root` Tokens

```css
:root {
  --bg:           oklch(96% 0.010 88);
  --surface:      oklch(99% 0.004 90);
  --surface-up:   oklch(92% 0.016 88);
  --fg:           oklch(13% 0.012 45);
  --fg-muted:     oklch(38% 0.015 45);
  --primary:      oklch(84% 0.185 88);
  --primary-fg:   oklch(12% 0.012 45);
  --accent:       oklch(62% 0.200 32);
  --ok:           oklch(55% 0.170 150);
  --warn:         oklch(75% 0.180 75);
  --err:          oklch(56% 0.220 25);
  --border:       oklch(13% 0.012 45);
  --shadow-hard:  4px 4px 0 oklch(13% 0.012 45);
  --focus-ring:   0 0 0 3px oklch(62% 0.200 32 / 0.7);
  --r-sm:         0px;
  --r:            0px;
  --r-lg:         0px;
  --dur-base:     120ms;
  --ease-out:     cubic-bezier(0.22, 1, 0.36, 1);
}

[data-theme="dark"] {
  --bg:           oklch(11% 0.018 48);
  --surface:      oklch(15% 0.020 48);
  --fg:           oklch(95% 0.008 82);
  --primary:      oklch(70% 0.165 55);
  --border:       oklch(88% 0.012 82);
  --shadow-hard:  4px 4px 0 oklch(70% 0.165 55);
}
```

## Typography Pairings

| Role | Font Family | Scale / Tracking |
|------|-------------|------------------|
| Display / H1 | `Clash Display` or `Playfair Display` (mixed upright `800` + `italic` `500`) | `clamp(3rem, 1.5rem + 5vw, 6.5rem)`, `line-height: 0.96`, `-0.04em` |
| Body | `General Sans` or `Satoshi` | `1rem`–`1.125rem`, `line-height: 1.55` |
| Labels / Indices | `Space Mono` (uppercase `01 / 02`) | `0.75rem`, `+0.08em` |

## Layout & Surface Rules

- **Zero radius, hard borders:** `2px solid var(--border)` with unblurred `var(--shadow-hard)` offset shadows that translate `(-2px, -2px)` on hover.
- **Asymmetric editorial flow:** Break symmetry with full-bleed horizontal rules, oversized typographic indices, and mixed-span split grids.
