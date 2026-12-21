---
id: html-explainer
role: explainer-author
when: —
after: []
reads: ["codebase_trace"]
needs: [{"capability":"codebase-explainer","label":"When explaining source code","when":"The request explains a bug fix, PR/diff, repository overview, module, or execution flow in real source code.","reason":"Codebase explainers must ground every claim, diagram, and snippet in verified file:line traces before HTML assembly."}]
outputs: ["explainer_html"]
checks: ["layers_and_context_complete", "self_contained_minimalist_ui", "operable_visual_and_table", "natural_prose_fidelity", "validator_passes"]
intents: [{"id":"mxplain.explain-concept","description":"Explain an abstract concept, algorithm, protocol, or technical process as a verified, offline single-file interactive HTML page.","excludes":["Short plain-text chat summaries not asking for an explainer page","Standalone fact-checking of an already built HTML explainer"]},{"id":"mxplain.explain-document","description":"Turn a research paper, article, PDF, RFC, or transcript into a pedagogical single-file interactive HTML explainer re-ordered for comprehension.","excludes":["Translating or editing a document without building an interactive HTML explainer","Standalone fact-checking of an already built HTML explainer"]},{"id":"mxplain.explain-code","description":"Assemble a single-file technical-minimalist interactive HTML explainer for a bug fix, diff, codebase overview, or code mechanism from a grounded codebase trace.","excludes":["Explaining non-code concepts or papers","Standalone fact-checking of an existing HTML explainer"]}]
intent_checks: {"mxplain.explain-concept":["layers_and_context_complete","self_contained_minimalist_ui","operable_visual_and_table","natural_prose_fidelity","validator_passes"],"mxplain.explain-document":["layers_and_context_complete","self_contained_minimalist_ui","operable_visual_and_table","natural_prose_fidelity","validator_passes"],"mxplain.explain-code":["layers_and_context_complete","self_contained_minimalist_ui","operable_visual_and_table","natural_prose_fidelity","validator_passes"]}
tools: [{"name":"file-read","purpose":"Read primary sources, starter HTML template, reference playbooks, and recorded codebase traces","required":true},{"name":"file-write","purpose":"Write the self-contained HTML explainer file into the workspace","required":true},{"name":"shell-exec","purpose":"Run the packaged structural validator and exercise a requested Visualize player offline","required":true}]
hooks: []
conflicts: []
resumable: true
---

# Interactive HTML Explainer

Turn any concept, paper, article, PDF, process, bug fix, or grounded codebase trace into a single, offline-ready, technical-minimalist interactive HTML page in the user's language.

## Behavior

For a new page following a separate audit, keep each file and its evidence distinct. Submit this page's html_path to its own final verification, even when the previous page passed.

1. Open `<package_root>/scripts/mxplain-skills/skills/mxplain/SKILL.source.md` and read the source references needed for the active intent:
   - When `mxplain.explain-concept` → `references/source-modes.md` (concept / process / architecture modes), `references/pedagogy-adhd.md`, `references/design-system.md`, `references/interactive-patterns.md`, and `assets/starter-template.html`.
   - When `mxplain.explain-document` → `references/source-modes.md` (paper / article / PDF / RFC / transcript mode, re-ordered for comprehension rather than raw TOC), plus pedagogy, design, interactive references, and starter template.
   - When `mxplain.explain-code` → consume `codebase_trace` from `recorded_outputs`, open `references/source-modes.md` (vibecoding bug fix / codebase modes, Architecture Delta or execution stepper), plus pedagogy, design, interactive references, and starter template.
2. Match the output HTML language (prose, labels, interactive controls, verification footer) to the user's request. Never add classroom quizzes unless explicitly requested.
3. Structure in comprehension order (never raw paper TOC order):
   - **Layer 1 (`data-layer="tldr"`):** 2-sentence core summary, 3-card Context & Impact Strip (`data-mxplain="context"`), collapsible prerequisites (`<details>`).
   - **Layer 2 (`data-layer="analogy"`):** Concrete toy example before abstract theory; every metaphor tagged `Analogy` with its breakdown limit.
   - **Layer 3 (`data-layer="mechanism"`):** 3–6 bounded steps, at least one operable SVG/Canvas widget (isolated IIFE computing real values, zero external CDNs/fonts), at least one X-vs-Y table, collapsible `<details>` deep dives, and the `data-mxplain="verification"` ledger.
4. Keep every `<p>` under 75 words (target 25–55), visible groups <= 5 items, full-width responsive app shell with sticky vertical sidebar on desktop (compact horizontal bar on mobile), reading progress bar + layer jump links, light/dark toggle, `:focus-visible`, `tabular-nums`, `forced-colors` border safety, and `prefers-reduced-motion`.
5. Use animation when following motion, state transitions, or parameter changes makes the mechanism easier to understand. Use the existing SVG/Canvas controls for a short sequence. When a Studio simulation adds explanatory value, keep a native visual that conveys the mechanism with reduced motion and insert a verified, CSP-compatible standalone Visualize HTML player at a `<!-- mxplain-visualize:demo -->` slot.

   `python "<package_root>/capabilities/assets/embed_visualize.py" <draft.html> <player.html> <output.html> --title "<title>" --open-label "<open>" --close-label "<close>"`

   The player opens on demand and is omitted when reduced motion is enabled. Node.js is required to check its embedded JavaScript. Auditing the player also requires Python Playwright and local Chrome or Chromium. For an optional player, use the native visual if the tools or a compatible build are unavailable. If Visualize is a hard requirement and the compatible player cannot be produced, ask before choosing another renderer.

   For the pinned Venturi example, build the local offline player with `node "<package_root>/capabilities/assets/visualize_venturi.mjs" <pinned-visualize-checkout> <player.html>`. The helper requires Node.js 24 and the pinned checkout's esbuild and Three.js dependencies. Verify the simulation and its teaching assumptions against independent evidence.

6. After `explainer-verify` locks facts (or before final save when running as the authoring step), apply `<package_root>/scripts/mxplain-skills/skills/mxplain/references/prose-humanize.md` to visible prose only with the 5-point fidelity check without altering HTML markup, facts, numbers, formulas, code, or caveats, then run:
   `python "<package_root>/capabilities/assets/validate_explainer.py" <output-file.html>`
   and fix every `ERROR` until exit code `0`.

## Output handoff

Return `explainer_html` as JSON `{"html_path": "...", "language": "...", "source_mode": "concept|document|code", "widgets": ["..."], "validator_exit": 0}`. When `codebase_trace` is in `recorded_outputs`, consume it directly instead of re-reading the repo. Follow every authoring step with `explainer-verify`. Submit the generated local HTML path and validation evidence via the coordinator's `step` command. The coordinator validates the file at handoff. Never edit `<state_dir>/map.md` or `<state_dir>/state.json` directly.

## Checks

- `layers_and_context_complete`: Page contains `tldr` (with `data-mxplain="context"` strip and collapsible prerequisites), `analogy` (concrete example + tagged analogy limit), `mechanism`, and `data-mxplain="verification"` in the user's language.
- `self_contained_minimalist_ui`: Single HTML file with inline CSS/JS, zero external CDNs or webfont links, light/dark toggle, `:focus-visible`, `tabular-nums`, and `prefers-reduced-motion`.
- `operable_visual_and_table`: At least one operable inline SVG/Canvas figure (Accessible SVG contract, real IIFE computation, zero Mermaid) and at least one X-vs-Y comparison table.
- `natural_prose_fidelity`: Visible prose passes `prose-humanize.md` de-AI and ADHD checks (<=75w paragraphs) without altering facts, numbers, formulas, code, or caveats.
- `validator_passes`: `validate_explainer.py <output-file.html>` exits with code `0` and zero reported `ERROR`s.

## Sources

Source: mxplain-skills (`https://github.com/acaprino/mxplain`, pinned release `v0.0.1`, commit `d0055c7ed6bab9fd22c14fc3382ab3d11d3573bc`, MIT).
- Selected paths: `skills/mxplain/SKILL.md` (`SKILL.source.md`), `assets/starter-template.html`, `references/source-modes.md`, `references/pedagogy-adhd.md`, `references/design-system.md`, `references/interactive-patterns.md`, `references/prose-humanize.md`, `scripts/validate_explainer.py`.
- Runtime dependencies: Python 3 stdlib (required for `validate_explainer.py`); Node.js is optional for native visuals and required for executable embedded players. A Visualize audit also uses Python Playwright and Chrome or Chromium.
- Relations: depends conditionally (`needs`) on `codebase-explainer` when explaining source code/diffs (`reads: ["codebase_trace"]`); followed by `explainer-verify` for mandatory claim-by-claim anti-hallucination auditing. Uses MXplain's native `references/prose-humanize.md` for Step 5 natural-prose polish without absorbing standalone prose-humanization tools. Source paths: `skills/mxplain/SKILL.md` Steps 1–7, `skills/mxplain/references/prose-humanize.md`.
