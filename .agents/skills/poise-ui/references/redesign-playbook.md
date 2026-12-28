# Redesign Playbook (Brownfield & `shadcn/ui`)

Follow this protocol in `redesign` mode when upgrading an existing codebase without breaking themes, component libraries, or Tailwind config.

## 1. Detect Tailwind Version First

Inspect `package.json` and global CSS before editing styles:

| Signal | Version | Action |
|--------|---------|--------|
| `tailwind.config.{js,ts,mjs,cjs}` + `@tailwind base;` | **Tailwind v3** | Keep `tailwind.config.*` intact unless migrating intentionally; map new OKLCH tokens via CSS custom properties inside `:root` and `theme.extend`. |
| `@import "tailwindcss";` + `@theme` in CSS (no config file) | **Tailwind v4** | Define tokens in `:root` / `[data-theme="dark"]` and expose them with `@theme inline { ... }` so theme toggling updates dynamically. |

## 2. Protect Existing `shadcn/ui` CSS Variables

Brownfield React/Next.js apps using `shadcn/ui` or Radix rely on canonical variable names. **Never delete or break these names:**

- `--background` / `--foreground`
- `--card` / `--card-foreground`
- `--popover` / `--popover-foreground`
- `--primary` / `--primary-foreground`
- `--secondary` / `--secondary-foreground`
- `--muted` / `--muted-foreground`
- `--accent` / `--accent-foreground`
- `--destructive` / `--destructive-foreground`
- `--border`, `--input`, `--ring`, `--radius`

### Safe Bridging Pattern

Upgrade legacy HSL/hex values to OKLCH **inside** the existing variable contract (or alias `poise-ui` semantic tokens onto them):

```css
:root {
  --background: oklch(98.5% 0.003 255);
  --foreground: oklch(16% 0.012 260);
  --primary: oklch(52% 0.160 258);
  --primary-foreground: oklch(99% 0.002 258);
  --border: oklch(90% 0.006 260);
  --radius: 0.625rem;
}
```

If Tailwind v3 wraps variables as `hsl(var(--primary))`, either update `tailwind.config.*` from `hsl(var(--...))` to `var(--...)` when converting values to `oklch(...)`, or keep the Tailwind v3 `hsl(...)` channel format until a dedicated v4 migration is approved. Never mix bare OKLCH channels inside an `hsl(...)` wrapper.

## 3. Incremental Refactor Sequence

1. **Baseline audit:** Run `visual_audit.py --static-dir <src>` (and `--url` if running) to log current hex leaks, contrast failures, overflow, and missing states.
2. **Token & typography bridge:** Replace hardcoded hex colors in components with existing semantic tokens; upgrade heading scale (`clamp()`) and negative tracking.
3. **Layout & state repair:** Break uniform card walls into intentional hierarchy, add missing skeletons/empty/error states, and add `:focus-visible`.
4. **Re-audit gate:** Re-run `visual_audit.py` and confirm zero regressions across both `1440x900` and `390x844`.
