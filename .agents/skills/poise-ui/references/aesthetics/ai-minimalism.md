# Aesthetic: AI Minimalism

Use for AI assistants, reasoning interfaces, clean SaaS workspaces, and document-centric products where clarity beats visual noise.

## OKLCH `:root` Tokens

```css
:root {
  --bg:           oklch(98.5% 0.003 255);
  --surface:      oklch(100% 0 0);
  --surface-up:   oklch(96% 0.004 255);
  --fg:           oklch(16% 0.012 260);
  --fg-muted:     oklch(46% 0.010 260);
  --fg-dim:       oklch(52% 0.009 260);
  --primary:      oklch(52% 0.160 258);
  --primary-fg:   oklch(99% 0.002 258);
  --ok:           oklch(52% 0.150 155);
  --warn:         oklch(68% 0.150 75);
  --err:          oklch(54% 0.200 25);
  --border:       oklch(90% 0.006 260);
  --focus-ring:   0 0 0 3px oklch(52% 0.160 258 / 0.35);
  --r-sm:         0.375rem;
  --r:            0.625rem;
  --r-lg:         1rem;
  --dur-base:     200ms;
  --ease-out:     cubic-bezier(0.22, 1, 0.36, 1);
}

[data-theme="dark"] {
  --bg:           oklch(11% 0.008 260);
  --surface:      oklch(15% 0.008 260);
  --surface-up:   oklch(19% 0.010 260);
  --fg:           oklch(95% 0.004 260);
  --fg-muted:     oklch(68% 0.008 260);
  --fg-dim:       oklch(62% 0.008 260);
  --border:       oklch(24% 0.008 260);
}
```

## Typography Pairings

| Role | Font Family | Scale / Tracking |
|------|-------------|------------------|
| Display / H1 | `Inter` (variable `wght` 650–750) | `clamp(2.25rem, 1.2rem + 3vw, 4rem)`, `-0.035em` |
| Body | `Inter` (`wght` 400–500) | `1rem`–`1.0625rem`, `line-height: 1.6`, `max-width: 65ch` |
| Mono / Prompts | `Geist Mono` or `JetBrains Mono` | `0.875rem`, `tabular-nums` |

## Layout & Surface Rules

- **Whitespace ratio:** Keep `>= 35%` open canvas; use hairline `1px solid var(--border)` instead of heavy drop shadows.
- **Single primary CTA:** One clear action per viewport; secondary controls stay text-ghost or `surface-up`.
- **Grain & Glow:** Subtle grain (`opacity: 0.02`) allowed; omit neon/radial glows.
