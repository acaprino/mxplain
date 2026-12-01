<!--
Editorial SVG diagram principles (deletion discipline, complexity budget,
4px SVG grid, orthogonal connectors, Architecture Delta, and Accessible SVG
contract) adapted from cathrynlavery/diagram-design
(https://github.com/cathrynlavery/diagram-design, MIT License).
-->

# Diagram Craft & Interactive Patterns

Visuals in `mxplain` exist to **clarify a mechanism**, never to decorate empty
space or dump tangled Mermaid boxes. Every schematic is hand-crafted inline SVG
(or Canvas for continuous simulation) that reads clearly at rest and lets the
reader poke real variables.

## 1. Philosophy — Zero Mermaid Slop

**The highest-quality diagram move is deletion.**

- **Ask first:** *Does the reader learn more from a diagram than from two clear
  sentences or a table?* Lists stay lists; attribute-only before/after stays a
  table; topology or data-flow changes earn a diagram.
- **Target density: 4/10.** Every node represents one distinct idea. Merge two
  nodes that always travel together. Remove any line whose relationship is
  already obvious from spatial alignment.
- **Complexity budget (hard default):** At most **9 nodes**, **12 connectors**,
  and **1–2 focal accent nodes** (`--accent`) per diagram. Lighting up 5 nodes
  erases the focal signal. Above 9 nodes, split into *Overview + Detail*.
- **Static-first rule:** The diagram must convey its complete meaning at rest
  (and under `prefers-reduced-motion: reduce`), even before any click. Controls
  let the reader *probe* or *step*, never hide the core picture behind autoplay.

## 2. Choose the Right Operable Visual

| Topic / Change Shape | Best Visual Pattern | What the Reader Controls |
| :--- | :--- | :--- |
| Topology refactor / bug fix / migration | **Architecture Delta** (`Before · Changes · After`) | Toggle or step through `ADDED / REMOVED / CHANGED / MOVED / REWIRED` entries |
| Request / code / protocol flow | **Interactive Execution Stepper (SVG)** | Prev / Next / Step pills + optional Happy vs. Failure path; live `file:line` & payload |
| Mathematical / ML formula | **Live Sandbox Calculator + SVG Bar/Arc Chart** | Input selector, scale/parameter slider, normalization or mask toggle |
| Data structure / algorithm | **Operation Playground (SVG/Canvas)** | Insert / Lookup / Step buttons; highlights visited nodes and comparisons |
| Architecture / trade-off decision | **Interactive Scenario Matrix / Sliders** | Workload toggles or sliders recomputing real trade-offs |

## 3. Editorial SVG Geometry & Connector Rules

1. **4px structural grid:** Snap every node `x`, `y`, `width`, `height`, and gap
   to multiples of `4px` (allowed node sizes: `80, 96, 112, 120, 144, 160, 200`;
   gaps: `20, 24, 32, 40, 48`; internal padding: `8, 12, 16`; radii: `4` or `6`).
2. **Draw connectors before boxes:** Paint `<path>` connectors first in SVG DOM
   order, then opaque node rects on top so lines never bleed through labels.
3. **No sloppy diagonal `<line>`s:** Reserve straight `<line>` for strictly
   horizontal or vertical segments (`x1 == x2` or `y1 == y2`). Between off-axis
   nodes, use **rounded orthogonal `<path>` elbows** (`r=8`, min `r=6`) or clean
   smooth `<path>` arcs. Leave and enter box edges perpendicularly at least `8px`
   from corners.
4. **Arrow labels clear the stroke (6–10px gap):** Place every connector label
   6–10px above (or beside for vertical lines) the stroke on an opaque paper
   mask rect — never directly *on top* of the line hiding the arrow.
5. **Prevent font-substitution clipping:** Budget text widths conservatively at
   `0.60em` per character (sans) / `0.62em` per character (mono) so system font
   fallbacks (`Consolas`, `Menlo`, `Segoe UI`) never clip inside node boxes.
6. **Horizontal legend at the bottom:** If a diagram needs a legend, place it
   as one clean horizontal row below a hairline divider — never floating inside
   the diagram canvas.

## 4. Architecture Delta Pattern (Vibecoding Bug Fixes & Refactors)

When explaining a code refactor, service extraction, or bug fix that changes how
components connect, use the **Before · Change Ledger · After** layout:

- **Lock the mental map:** Copy unchanged node `(x, y)` coordinates verbatim from
  *Before* to *After*. Only move a node if movement itself is a `MOVED` change.
- **Redundant non-color encoding:** Never rely on color alone. Pair quiet neutral
  unchanged nodes with explicit change markers + a short center ledger:
  - `+ ADDED` (solid accent outline + `+` tag)
  - `− REMOVED` (dashed outline/path + `−` tag)
  - `Δ CHANGED` (inset rule + `old -> new` ledger line)
  - `MOVED` / `REWIRED` (explicit old -> new location or endpoints in ledger)
- **Budget:** At most **8 unique components**, **10 relationships**, and **8
  ledger entries** across the delta.

## 5. Accessible SVG Contract

Every informational `<svg>` follows this exact structure:

```html
<svg id="attn-svg" viewBox="0 0 680 206" role="img"
     aria-labelledby="attn-svg-title attn-svg-desc">
  <title id="attn-svg-title">Scaled dot-product attention weights</title>
  <desc id="attn-svg-desc">Shows live softmax weights from the selected query token to each key token.</desc>
  <!-- connectors first, then opaque nodes and labels -->
</svg>
```

1. Set `role="img"` and `aria-labelledby="<slug>-title <slug>-desc"`.
2. Put `<title>` as the **first child** of `<svg>`, before `<defs>`.
3. Always prefix IDs (`<slug>-title`, `<slug>-desc`) so multiple diagrams never
   collide — bare `id="title"` or `id="desc"` is forbidden.
4. Keep `<title>` short (<= 60 chars) and write `<desc>` about the *meaning*
   (updated dynamically when interactive widgets change values), never a
   shape-by-shape geometry narration.
5. Decorative-only SVGs use `aria-hidden="true"` instead.

## 6. JavaScript Hygiene & X-vs-Y Tables

1. **Isolate every widget in its own IIFE:** `(() => { ... })();` with pure math
   or state functions at the top so `mxplain-verify` can audit them directly.
2. **Real computation, never theater:** Compute every displayed number from the
   actual formula or code logic. Never fake hardcoded curves or animations that
   contradict the prose.
3. **Zero layout shift:** Reserve stable min-heights on live notes and apply
   `.tabular` (`font-variant-numeric: tabular-nums`) on every numeric readout.
4. **Native keyboard controls:** Use `<button>`, `<input type="range">`,
   `<select>`, `<details>` — never clickable `<div>`s. Wrap wide SVGs and tables
   in `tabindex="0" role="region"` `overflow-x: auto` containers.
5. **X-vs-Y Comparison Tables:** 3–5 columns, 4–7 rows max, cells <= 12 words,
   `<th scope="col">` / `<th scope="row">`, right-aligned `.num` headers and cells
   for numeric quantities.
