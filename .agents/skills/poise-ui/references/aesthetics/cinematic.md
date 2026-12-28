# Aesthetic: Cinematic

Use for high-craft product launches, AI flagship marketing sites, bento feature showcases, and interactive pricing pages.

## OKLCH `:root` Tokens

```css
:root {
  --bg:           oklch(10% 0.010 235);
  --surface:      oklch(14% 0.012 235);
  --surface-up:   oklch(19% 0.014 235);
  --fg:           oklch(96% 0.006 85);
  --fg-muted:     oklch(69% 0.010 235);
  --primary:      oklch(70% 0.140 212);
  --primary-fg:   oklch(12% 0.014 212);
  --ok:           oklch(66% 0.160 155);
  --warn:         oklch(76% 0.165 72);
  --err:          oklch(62% 0.210 25);
  --border:       oklch(25% 0.012 235);
  --focus-ring:   0 0 0 3px oklch(70% 0.140 212 / 0.50);
  --r-sm:         0.375rem;
  --r:            0.875rem;
  --r-lg:         1.375rem;
  --dur-base:     250ms;
  --ease-out:     cubic-bezier(0.22, 1, 0.36, 1);
}
```

## Typography Pairings

| Role | Font Family | Scale / Tracking |
|------|-------------|------------------|
| Display / H1 | `Cabinet Grotesk` (`wght` 750–850) | `clamp(2.75rem, 1.2rem + 4.5vw, 5.75rem)`, `line-height: 0.94`, `-0.04em` |
| Body | `Satoshi` or `General Sans` | `1rem`–`1.125rem`, `line-height: 1.6` |
| Eyebrows / Specs | `Geist Mono` | `0.8125rem`, `+0.03em` |

## Layout & Surface Rules

- **Liquid glass utility:** Use `oklch(100% 0 0 / 0.06)` + `backdrop-filter: blur(20px) saturate(160%)` + `1px solid oklch(100% 0 0 / 0.12)` and verify alpha-composited contrast stays `>= 4.5:1`.
- **Asymmetric bento grids:** Mix `span-2` interactive demo cards with compact stat tiles; never emit 3 identical static icon cards.
- **Scroll-driven reveals:** Pair `animation-timeline: view()` and `@starting-style` dialogs with `@media (prefers-reduced-motion: reduce)` fallbacks.
