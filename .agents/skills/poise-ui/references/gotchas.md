# Stack Gotchas & Complete UI States

Apply these guards when generating or auditing modern React, Next.js 16, and Tailwind v4 interfaces.

## 1. Next.js 16 Breaking Changes

- **Smooth scroll opt-in:** Set `data-scroll-behavior="smooth"` on `<html>` instead of global `html { scroll-behavior: smooth; }` so Next.js 16 App Router instant route transitions are not slowed down.
- **Async Request APIs (mandatory `await`):** In App Router pages, layouts, and route handlers, `params`, `searchParams`, `cookies()`, `headers()`, and `draftMode()` are asynchronous. Always `await` them (never read `cookies().get(...)` or `params.id` synchronously).
- **`proxy.ts` replaces `middleware.ts`:** Name the request interception file `proxy.ts` (or `src/proxy.ts`) and export `export function proxy(request: NextRequest)` — do not scaffold legacy `middleware.ts`.
- **No `next lint`:** `next lint` is removed in Next.js 16. Configure ESLint flat config (`eslint.config.mjs`) or Biome 2.x (`npx @biomejs/biome@^2.6 check .`) directly in `package.json` scripts.

## 2. Tailwind v4 `@theme` Traps

- **Use `@theme inline` for runtime-mutable tokens:** Inside Tailwind v4, `@theme { --color-bg: var(--bg); }` can inline or freeze references when resolving theme switches. Use `@theme inline` so utility classes (`bg-bg`, `text-fg`, `border-border`) resolve `var(--bg)` dynamically across light/dark modes.
- **Avoid `@apply` over complex custom utilities:** Keep `.liquid-glass` and `@starting-style` rules in standard CSS layers rather than `@apply` chains.
- **Check arbitrary color tokens:** Never write `bg-[#12131a]` or `text-[#e5e7eb]` in JSX; bind utilities to semantic tokens (`bg-surface`, `text-fg-muted`).

## 3. `@starting-style` + `allow-discrete`

When animating elements transitioning from `display: none` (e.g., `<dialog open>`, `[popover]:popover-open`, conditional drawers):

```css
.dialog-panel {
  opacity: 0;
  transform: translateY(8px) scale(0.98);
  transition:
    opacity 200ms var(--ease-out),
    transform 200ms var(--ease-out),
    display 200ms allow-discrete,
    overlay 200ms allow-discrete;
}

.dialog-panel[open] {
  opacity: 1;
  transform: translateY(0) scale(1);
}

@starting-style {
  .dialog-panel[open] {
    opacity: 0;
    transform: translateY(8px) scale(0.98);
  }
}

@media (prefers-reduced-motion: reduce) {
  .dialog-panel { transition: none; }
}
```

## 4. Complete UI States Checklist

Every non-trivial screen or widget must implement all 5 states before passing review:

1. **Loading skeletons:** Geometry-matched placeholder blocks with `aria-busy="true"` and subtle pulse (respecting `prefers-reduced-motion`), never centered generic spinners alone.
2. **Empty states:** Clear message explaining why nothing is shown plus a primary CTA to create or reset filters.
3. **Error boundaries:** Route-level `error.tsx` or React `ErrorBoundary` displaying a concise failure summary and a working `Retry` button.
4. **Form validation:** Explicit `<label for=...>` (or `aria-label`), `aria-invalid="true"` on invalid controls, and `aria-describedby` pointing to inline validation text.
5. **Keyboard `:focus-visible`:** Every link, button, tab, and form input shows a high-contrast `>= 3:1` focus indicator on keyboard navigation.
