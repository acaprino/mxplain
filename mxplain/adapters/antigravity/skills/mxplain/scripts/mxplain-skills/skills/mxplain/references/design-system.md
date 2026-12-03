# Design System — Fixed Technical Minimalist

Every `mxplain` explainer shares one unmistakable, fixed visual identity:
**technical minimalist interactive documentation**. Crisp, fast to scan, zero
decorative clutter, and 100% offline self-contained.

## 1. Visual Principles

- **Clarity over decoration:** Hairline `1px` borders, quiet blue-tinted neutral
  surfaces, subtle 3-layer card elevation so white surfaces lift crisply off the
  canvas, and one purposeful technical accent hue (`242.7°`).
- **Zero generic AI cliches:** No purple-blue hero gradients, no glassmorphism,
  no floating glowing orbs, no emoji bullets, no pure `#000000` on `#FFFFFF` glare.
- **Offline speed:** Zero external fonts, CSS frameworks, or JS CDNs. System UI
  and monospace font stacks render instantaneously with zero layout shift.
- **Accessible by default:** WCAG AA+ contrast in both light and dark modes,
  visible `:focus-visible` rings, semantic landmarks, `color-scheme`, and
  `prefers-reduced-motion` support.

## 2. Color Tokens (Blue-Tinted Neutrals & Hue-Locked Accent)

### Light Theme (Default)
| Token | Hex | Role |
| :--- | :--- | :--- |
| `--bg` | `#F4F7FA` | Cool blue-tinted page canvas (distinct from elevated cards) |
| `--surface` | `#FCFDFE` | Cards, sidebar, interactive panels, tables (soft off-white, zero `#FFFFFF` glare) |
| `--surface-subtle` | `#EBF0F6` | Code chips, table headers, figure bars, metric tiles |
| `--border` | `#D5DFE9` | Crisp 1px structural hairlines |
| `--border-strong` | `#64748B` | Resting interactive control borders (4.76:1 on `#FCFDFE`, AA UI safe) |
| `--ink` | `#0F172A` | Primary headings & emphasized tokens |
| `--ink-secondary` | `#1E293B` | Body prose (13.61:1 on `#F4F7FA`, 14.37:1 on `#FCFDFE`) |
| `--ink-muted` | `#475569` | Captions, metadata, axis labels (6.61:1 on `#EBF0F6`) |
| `--accent` | `#0369A1` | Interactive focus, active controls, links (`oklch(0.500 0.119 242.7)`) |
| `--accent-soft` | `#E0F2FE` | Active pills, highlighted SVG nodes |
| `--accent-ink` | `#075985` | Text on `--accent-soft` |
| `--on-accent` | `#F8FAFC` | Foreground text on solid `--accent` |

### Dark Theme (`[data-theme="dark"]`)
Same `242.7°` accent hue with ~25% lower chroma so dark mode reads calm instead of vibrating:

| Token | Hex | Role |
| :--- | :--- | :--- |
| `--bg` | `#0B0F17` | Page canvas |
| `--surface` | `#111827` | Cards, interactive panels, tables |
| `--surface-subtle` | `#182234` | Code chips, table headers, metric tiles |
| `--border` | `#253247` | Crisp 1px structural hairlines |
| `--border-strong` | `#64748B` | Resting control borders (3.73:1 on `#111827`, AA UI safe) |
| `--ink` | `#F1F5F9` | Primary headings & emphasized tokens |
| `--ink-secondary` | `#DBE4F0` | Body prose |
| `--ink-muted` | `#94A3B8` | Captions, metadata, axis labels |
| `--accent` | `#77B2DF` | Calmed dark accent (`oklch(0.740 0.090 242.7)`, 7.79:1 on `#111827`) |
| `--accent-soft` | `#132B3D` | Active pills, highlighted SVG nodes |
| `--accent-ink` | `#A2D1F6` | Text on `--accent-soft` (9.01:1 contrast) |
| `--on-accent` | `#0B0F17` | Foreground text on solid `--accent` (8.42:1 contrast) |

### Epistemic & Status Badges (Tinted Text on Colored Fills)
- **Verified:** Light `#065F46` on `#ECFDF5` (border `#A7F3D0`); Dark `#6EE7B7` on `#062E22` (border `#065F46`).
- **Analogy:** Light `#92400E` on `#FFFBEB` (border `#FDE68A`); Dark `#FCD34D` on `#2E2005` (border `#78350F`).
- **Computed:** Light `#075985` on `#F0F9FF` (border `#BAE6FD`); Dark `#A2D1F6` on `#132B3D` (border `#254F6E`).
- **Limit:** Light `#9F1239` on `#FFF1F2` (border `#FECDD3`); Dark `#FDA4AF` on `#350B17` (border `#881337`). Always tint callout body text to `--badge-limit-ink` instead of black.

### Elevation (3-Layer Subtle Shadow)
```css
--shadow-surface:
  0 0 0 1px rgb(15 23 42 / 0.06),
  0 2px 4px rgb(15 23 42 / 0.05),
  0 10px 24px -6px rgb(15 23 42 / 0.09);
```

## 3. Typography, Line Heights & Spacing Scale

- **Sans:** `system-ui, -apple-system, "Segoe UI", Roboto, sans-serif` (zero external webfont requests; renders crisp and native on Windows/macOS/Linux)
- **Mono:** `"Cascadia Mono", "Cascadia Code", Consolas, ui-monospace, monospace`
- **Base prose (compact technical UI scale):** `14px` (`0.875rem`) mobile & desktop (`15px` optional for long prose), weight `400` (never bold an entire paragraph), `--lh-body: 1.5`, filling its parent card/section cleanly without an inner `68ch` cap that leaves dead right-hand whitespace.
- **Headings (Sentence case, compact 600 weight — never giant blog headlines or ALL CAPS UI chrome):**
  - `h1`: `22px` (`1.375rem`), weight `600`, `--lh-display: 1.3`, letter-spacing `-0.015em`, `text-wrap: balance`
  - `h2`: `18px` (`1.125rem`), weight `600`, `--lh-heading: 1.35`, letter-spacing `-0.015em` (prefixed with mono layer index `01`–`03`)
  - `h3`: `15px` (`0.9375rem`), weight `600`, line-height `1.35`, margin `28px 0 8px` (at least 2× more space above than below)
- **Controls:** `13px` (`0.8125rem`), `--lh-control: 1.35`, compact `padding: 6px 12px` on desktop (`min-height: 44px` on `@media (pointer: coarse)`).
- **Tables & numbers:** `13.5px–14px`, right-align every numeric quantity column (`.num { text-align: right; font-variant-numeric: tabular-nums; }`) with matching right-aligned headers.
- **Spacing scale (4px base):** `--space-1` (`4px`) through `--space-9` (`56px`).

## 4. Layout Structure (Full-Width Responsive App Shell + Vertical Sidebar)

- **Fluid responsive shell with proportional optical ceiling:**
  - **Desktop (`> 820px`):** 2-column CSS Grid (`grid-template-columns: clamp(208px, 19vw, 252px) minmax(0, 1fr); min-height: 100dvh;`). Left sticky full-height `.sidebar` holds the brand, vertical layer jump links (`01`–`03`), reading progress bar, and theme toggle. Right `.workspace` fills the remaining viewport, with `main` and `.footer-shell` capped at `max-width: 1120px` (`margin-inline: auto; padding: 24px clamp(16px, 2.5vw, 32px)`) so prose, cards, grids, and tables fill their containers cleanly without dead internal right-hand gaps.
  - **SVG optical scale cap (never blow up diagrams):** Never let an inline `<svg>` stretch unboundedly to `width: 100%` of a wide panel. Always cap `.svg-wrap svg` / `.figure-body svg` at `max-width: 760px` (roughly `1.1×–1.15×` a `640–680px` `viewBox`, centered with `margin-inline: auto`) so diagram text stays aligned with body typography instead of turning giant and disproportionate.
  - **Tablet & Mobile (`<= 820px`):** collapses to 1 column (`grid-template-columns: 1fr`). The `.sidebar` becomes a sticky compact top bar: Row 1 brand + theme toggle, Row 2 full-width 3-column horizontal layer nav (scrollable if needed, zero clipping), and the reading progress bar along the bottom edge.
  - **Small phones (`<= 540px`):** tighter card padding (`12px–16px`), `viewport-fit=cover`, and full-width wrapping controls.
- **Balanced grids:**
  - Pair Analogy + "Where the analogy breaks" side-by-side in `.two-col` (`repeat(auto-fit, minmax(min(280px, 100%), 1fr))`).
  - Use a 2×2 `.steps-grid` (`minmax(min(280px, 100%), 1fr)`) for 4-step mechanisms so inline code formulas never wrap awkwardly.
- **Scrollable figures/tables:** Wrap wide `<svg>` and `<table>` elements in `tabindex="0" role="region"` `overflow-x: auto` wrappers.

## 5. Motion & Interaction States

- Gate `:hover` styles inside `@media (hover: hover)` and keep active press at `transform: scale(0.97)` with `150ms ease-out` transitions on named properties.
- Never change `font-weight` on hover/selection in flex rows (use border/fill/inset shadow to avoid layout shift).
- Include `@media (forced-colors: active)` border preservation for elevated surfaces.
- Always include `@media (prefers-reduced-motion: reduce)` zeroing transforms and smooth scrolling while preserving clear color state changes.
