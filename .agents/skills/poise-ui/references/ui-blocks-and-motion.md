# Modern UI Blocks, App Shells & Motion Choreography

Use this reference when designing SaaS dashboards, interactive bento landing pages, or 2D interfaces layered over 3D canvases. Preserve the active aesthetic's OKLCH `:root` tokens—borrow structure and interaction mechanics, never hardcoded third-party colors.

## 1. Data-Dense App Shells & Dashboards

Structure production dashboards and admin workspaces with clear spatial hierarchy:

- **App Frame:** Collapsible inset sidebar (`240px` expanded / `64px` icon rail on desktop; off-canvas drawer on `< 768px`) paired with a sticky translucent top bar (`backdrop-filter: blur(12px)`) carrying breadcrumbs, global command trigger (`Cmd+K`), and status pill.
- **KPI Metric Rail:** 3–4 compact cards using `font-variant-numeric: tabular-nums`, muted uppercase/small label, prominent figure, and a semantic delta pill (`--ok` / `--warn` / `--err`)—never oversized icons crowding the numbers.
- **Data Tables (TanStack Pattern):** Sticky header row, subtle zebra or hairline `1px` row dividers, right-aligned numeric columns (`tabular-nums`), compact faceted filter pills above the table, explicit empty-filter recovery state, and `overflow-x: auto` wrapper inside `min-width: 0` cards so `390px` mobile viewports never overflow.
- **Token Preservation:** When extending existing `shadcn/ui` projects, map components onto `--background`, `--card`, `--muted`, `--border`, `--primary`, and `--ring` rather than introducing parallel color systems.

## 2. Live Micro-Demo Bento Grids

Avoid uniform 3-card grids containing only a generic icon and two lines of body copy. Build asymmetric bento layouts (`grid-template-columns: repeat(12, minmax(0, 1fr))` mixing `span-7` / `span-5` and `span-4` tiles) where each card hosts a focused miniature UI artifact:

- **Analytics tile:** Crisp inline SVG area/sparkline chart with real axis ticks and hover/focus callout.
- **Controls tile:** Working accessible `<button role="switch" aria-checked="...">` feature-flag rows.
- **Developer tile:** Compact typed SDK snippet or API response preview in monospace with copy button.
- **Status / Network tile:** Dotted edge grid, live latency readout, or overlapping team avatar stack with `+N` overflow badge.
- **Spotlight Border Interaction:** Track `--mx` and `--my` on pointer hover to illuminate a subtle `1px` radial border highlight (`oklch(100% 0 0 / 0.14)` on dark surfaces; `oklch(20% 0 0 / 0.10)` on light surfaces) without blurring text contrast.

## 3. Editorial Motion & Micro-Interactions

Keep motion purposeful, GPU-composited (`transform`, `opacity`, `clip-path`), and gated by `@media (prefers-reduced-motion: reduce)`:

- **Staggered Line Reveals:** Mask hero headlines with `overflow: hidden` wrappers and translate lines `100% → 0%` over `450ms` using `cubic-bezier(0.22, 1, 0.36, 1)` with `60ms` stagger.
- **Tactile Controls:** Apply crisp `140ms` surface/border transitions on hover and subtle `scale(0.98)` press feedback on primary buttons; never animate layout properties (`width`, `height`, `top`, `left`).
- **Scroll-Linked Progress:** Use CSS `animation-timeline: view()` (`animation-range: entry 0% cover 30%`) for subtle card entrance shifts (`translateY(16px) → 0`), falling back cleanly to static visibility when unsupported or when reduced motion is enabled.

## 4. Layering 2D UI Over 3D WebGL Canvases

When building the 2D HUD, typography, and controls over a 3D scene (delegating WebGL/Three.js implementation to `webgl-pro-max`):

- Place the canvas container at `position: fixed; inset: 0; pointer-events: none; z-index: 0;`.
- Place UI sections in a foreground flow (`position: relative; z-index: 1;`) and apply `pointer-events: auto` only on interactive cards, links, and forms so background pointer parallax stays responsive without trapping scroll.
- Add a subtle radial or linear scrim behind foreground headlines so text maintains `>= 4.5:1` contrast regardless of camera orbit or specular reflections behind it.
