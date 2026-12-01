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
| `--bg` | `#F4F7FA` | Cool blue-tinted page canvas (distinct from white cards) |
| `--surface` | `#FFFFFF` | Cards, interactive panels, tables |
| `--surface-subtle` | `#EBF0F6` | Code chips, table headers, figure bars, metric tiles |
| `--border` | `#D5DFE9` | Crisp 1px structural hairlines |
| `--border-strong` | `#64748B` | Resting interactive control borders (4.76:1 on `#FFFFFF`, AA UI safe) |
| `--ink` | `#0F172A` | Primary headings & emphasized tokens |
| `--ink-secondary` | `#1E293B` | Body prose (13.61:1 on `#F4F7FA`, 14.63:1 on `#FFFFFF`) |
| `--ink-muted` | `#475569` | Captions, metadata, axis labels (6.61:1 on `#EBF0F6`) |
| `--accent` | `#0369A1` | Interactive focus, active controls, links (`oklch(0.500 0.119 242.7)`) |
| `--accent-soft` | `#E0F2FE` | Active pills, highlighted SVG nodes |
| `--accent-ink` | `#075985` | Text on `--accent-soft` |
| `--on-accent` | `#FFFFFF` | Foreground text on solid `--accent` |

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

- **Sans:** `system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif`
- **Mono:** `ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace`
- **Base prose:** `1rem` mobile / `1.0625rem` (`17px`) desktop, weight `400` (never bold an entire paragraph), `--lh-body: 1.5`, measure capped at `68ch`.
- **Headings (Sentence case, never ALL CAPS UI chrome):**
  - `h1`: `clamp(1.85rem, 3.2vw, 2.5rem)`, weight `700`, `--lh-display: 1.15`, letter-spacing `-0.025em`
  - `h2`: `1.45rem`, weight `700`, `--lh-heading: 1.25` (prefixed with mono layer index `01`–`03`)
  - `h3`: `1.15rem`, weight `650`, line-height `1.3`, margin `48px 0 8px` (at least 2× more space above than below)
- **Controls:** `--lh-control: 1.4`, horizontal padding `2×` vertical padding (`padding: 8px 16px`), label fills ~50% of button height.
- **Tables & numbers:** Right-align every numeric quantity column (`.num { text-align: right; font-variant-numeric: tabular-nums; }`) with matching right-aligned headers.
- **Spacing scale (4px base):** `--space-1` (`4px`) through `--space-9` (`56px`).

## 4. Layout Structure

- **Container width:** `max-width: 860px` centered (`20px` mobile / `32px` desktop padding). Tight enough that `68ch` prose fills cards naturally without dead right-hand whitespace while giving interactive SVGs and tables ample breathing room.
- **Responsive sticky topbar:**
  - Desktop (`>= 720px`): single row — brand left, 3 layer jump links center, theme toggle right.
  - Mobile (`< 720px`): clean 2-row grid — Row 1 brand + theme toggle, Row 2 full-width 3-column layer nav (zero clipping or truncation).
- **Balanced grids:**
  - Pair Analogy + "Where the analogy breaks" side-by-side in `.two-col` (`repeat(auto-fit, minmax(min(280px, 100%), 1fr))`).
  - Use a 2×2 `.steps-grid` (`minmax(min(280px, 100%), 1fr)`) for 4-step mechanisms so inline code formulas never wrap awkwardly.
- **Scrollable figures/tables:** Wrap wide `<svg>` and `<table>` elements in `tabindex="0" role="region"` `overflow-x: auto` wrappers.

## 5. Motion & Interaction States

- Gate `:hover` styles inside `@media (hover: hover)` and keep active press at `transform: scale(0.97)` with `150ms ease-out` transitions on named properties.
- Never change `font-weight` on hover/selection in flex rows (use border/fill/inset shadow to avoid layout shift).
- Always include `@media (prefers-reduced-motion: reduce)` zeroing transforms and smooth scrolling while preserving clear color state changes.
