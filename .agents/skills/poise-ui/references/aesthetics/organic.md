# Aesthetic: Organic

Use for health, wellness, sustainability, education, and human-centered consumer apps.

## OKLCH `:root` Tokens

```css
:root {
  --bg:           oklch(97% 0.012 135);
  --surface:      oklch(99.5% 0.004 120);
  --surface-up:   oklch(93% 0.018 135);
  --fg:           oklch(21% 0.022 145);
  --fg-muted:     oklch(45% 0.018 145);
  --primary:      oklch(49% 0.125 152);
  --primary-fg:   oklch(98% 0.005 140);
  --accent:       oklch(72% 0.115 58);
  --ok:           oklch(50% 0.140 152);
  --warn:         oklch(72% 0.140 72);
  --err:          oklch(54% 0.185 28);
  --border:       oklch(87% 0.016 135);
  --focus-ring:   0 0 0 3px oklch(49% 0.125 152 / 0.4);
  --r-sm:         0.5rem;
  --r:            1.125rem;
  --r-lg:         1.75rem;
  --dur-base:     300ms;
  --ease-out:     cubic-bezier(0.25, 1, 0.5, 1);
}
```

## Typography Pairings

| Role | Font Family | Scale / Tracking |
|------|-------------|------------------|
| Display / H1 | `Fraunces` or `Sora` (`wght` 600–700) | `clamp(2.25rem, 1rem + 3.5vw, 4.5rem)`, `-0.025em` |
| Body | `Nunito Sans` or `Plus Jakarta Sans` | `1rem`–`1.0625rem`, `line-height: 1.65` |
| Captions / Tags | `Sora` (`wght` 500) | `0.8125rem`, `+0.02em` |

## Layout & Surface Rules

- **Soft curves & calm rhythm:** Generous section breathing room (`64px`–`112px`), `18px`–`28px` card radii, and subtle SVG curved dividers or soft radial washes.
- **Tactile warmth:** Subtle paper grain (`opacity: 0.025`), calm motion (`300ms`–`450ms` ease-out), zero jarring flashes.
