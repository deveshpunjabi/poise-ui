# Aesthetic: Digital Naturalism

Use for architectural publications, tactile consumer brands, studio commerce, note-taking tools, and calm editorial interfaces grounded in warm stone and archival paper.

## OKLCH `:root` Tokens (Verified >= 5.8:1 AA)

```css
:root {
  --bg:           oklch(95.5% 0.012 82);   /* warm travertine paper */
  --surface:      oklch(98.5% 0.007 84);   /* elevated linen card */
  --surface-up:   oklch(91.8% 0.016 80);   /* recessed stone well */
  --fg:           oklch(21.5% 0.014 65);   /* espresso ink (15.39:1 on --bg) */
  --fg-muted:     oklch(43.0% 0.015 70);   /* weathered clay (7.13:1 on --bg) */
  --fg-dim:       oklch(47.5% 0.014 72);   /* secondary caption (5.87:1 on --bg) */
  --primary:      oklch(43.5% 0.105 42);   /* terracotta ochre (7.28:1 on --bg) */
  --primary-fg:   oklch(98.5% 0.006 82);   /* linen on terracotta (7.95:1) */
  --accent:       oklch(44.0% 0.085 145);  /* deep moss ink (6.56:1 on --bg) */
  --ok:           oklch(44.0% 0.110 148);
  --warn:         oklch(52.0% 0.125 68);
  --err:          oklch(46.0% 0.165 26);
  --border:       oklch(84.0% 0.016 78);
  --focus-ring:   0 0 0 3px oklch(43.5% 0.105 42 / 0.45);
  --r-sm:         0.25rem;
  --r:            0.625rem;
  --r-lg:         1.125rem;
  --dur-base:     240ms;
  --ease-out:     cubic-bezier(0.22, 1, 0.36, 1);
}
```

## Typography Pairings

| Role | Font Family | Scale / Tracking |
|------|-------------|------------------|
| Display / H1 | `Newsreader` or `Instrument Serif` (`wght` 400–600) | `clamp(2.25rem, 1.1rem + 3.4vw, 4.75rem)`, `-0.028em` |
| Body | `Plus Jakarta Sans` or `Inter` | `1rem`–`1.0625rem`, `line-height: 1.65`, `max-width: 62ch` |
| Metadata / Indices | `JetBrains Mono` or `IBM Plex Mono` | `0.8125rem`, `font-variant-numeric: tabular-nums` |

## Layout & Surface Rules

- **Warm daylight depth:** Separate layers using hairline `1px` `--border` strokes and gentle luminance steps (`--surface-up` -> `--bg` -> `--surface`) rather than dark drop shadows or frosted blur behind body copy.
- **Tactile pacing:** Pair asymmetric editorial columns (`7 / 5` splits), generous vertical rhythm (`64px`–`104px`), and WCAG 2.2 compliant interactive controls (`>= 24x24px` minimum target size; `>= 44x44px` on primary mobile buttons).
- **Agentic / MX semantics:** Use native `<button>`, `<a href>`, `<label>`, and clear `aria-label` landmarks; never build fake clickable `<div>` triggers.
