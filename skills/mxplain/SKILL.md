---
name: mxplain
description: >-
  Explain any concept, bug fix, code change, research paper, article, PDF, or
  process as a verified, self-contained, technical-minimalist interactive HTML
  page. Built for vibecoding and fast technical orientation: opens with
  impacted feature, root-cause context, and blast radius before Feynman
  progressive depth, ADHD-friendly chunking, operable SVG/Canvas visuals,
  X-vs-Y tables, and a mandatory claim-by-claim anti-hallucination gate. Use
  whenever the user asks to explain, break down, or understand a bug fix, code
  change, topic, or document. For repositories, diffs, or source-code
  mechanisms, delegate intake to `mxplain-codebase`.
license: MIT
compatibility: >-
  Works with Antigravity, Claude Code, Gemini CLI, Codex, Cursor, and any
  Agent Skills host. Python 3 (standard library only) is optional for running
  the HTML validator script; Node.js is optional for JS syntax verification.
metadata:
  plugin: mxplain
  version: "0.0.1"
---

# MXplain — Interactive Technical Explainer

Turn any subject into a single, offline-ready, technical-minimalist HTML explainer
that a reader can scan in 30 seconds and genuinely master in 10 minutes.

**Language rule:** These instructions are in English for maximum cross-model
precision. **Always write the generated HTML page (prose, labels, interactive
controls, and verification footer) in the same language as the user's request.**

## When to Delegate

- **Bug fix, PR/diff, repository, module, or source-code mechanism:** Follow
  [mxplain-codebase](../mxplain-codebase/SKILL.md) for grounded code intake,
  impacted-feature mapping, and `file:line` tracing, then return here for HTML
  assembly and validation.
- **Fact-checking an existing explainer without rewriting it from scratch:** Run
  [mxplain-verify](../mxplain-verify/SKILL.md) directly.

## Workflow (Always Run in Order)

### 1. Intake and Grounding
1. Identify the source mode and read [source-modes.md](./references/source-modes.md):
   - **Bug Fix / Code Change / Feature (Vibecoding)** (hand off intake to `mxplain-codebase`)
   - **Codebase / Mechanism** (hand off intake to `mxplain-codebase`)
   - **Abstract Concept** (algorithm, physics, finance, protocol, architecture)
   - **Document / Paper / Article / PDF** (local file, pasted text, or URL)
   - **Process / Architecture / Decision** (workflow, trade-offs, system design)
2. Ground the **real-world context first**: what product feature, user flow, or
   practical reality this belongs to, why the problem happens (symptom -> root
   cause), and what is inside vs. outside scope.
3. Read the primary source or verify canonical facts *before* outlining. Never invent
   numbers, quotes, citations, APIs, benchmarks, or formulas from vague recall.
4. Separate **verified facts** from **intuitive analogies** in your working notes.
   An analogy is a learning bridge, never a hidden factual claim.

### 2. Pedagogical Outline (Context + Feynman + ADHD)
Read [pedagogy-adhd.md](./references/pedagogy-adhd.md) and structure the page in
pedagogical comprehension order — **not** the source document's original section order:

1. **Layer 1 — Context & 2-Line Core (`data-layer="tldr"`)**:
   Orient the reader *before* explaining mechanics:
   - **2-sentence core summary** in plain words (what happened / what it does + why it exists).
   - **Context & Impact Strip (`data-mxplain="context"`)** — 3 compact cards:
     1. *Impacted feature / Real-world context* (where this lives and what user flow or reality it touches)
     2. *Why it happens / Problem solved* (the symptom & root cause, or the bottleneck it removes)
     3. *Scope / What changes* (exact blast radius — what is in scope vs. untouched)
   - Collapsible `<details>` block for **Optional Prerequisites** so experienced
     readers skip straight ahead while beginners never feel lost.
2. **Layer 2 — Concrete Example & Analogy (`data-layer="analogy"`)**:
   **Concrete toy example BEFORE abstract theory.** Walk through tiny, real numbers
   or a tangible scenario. Explicitly tag any metaphor with an `Analogy` badge and
   state *where the analogy breaks down*.
3. **Layer 3 — Real Mechanism & Visual Walkthrough (`data-layer="mechanism"`)**:
   Show how it actually works step by step:
   - At least **one operable visual figure** (hand-crafted inline SVG or Canvas
     with sliders, steppers, toggles, or live computed values — **zero Mermaid
     slop**, max **9 nodes / 12 connectors / 1–2 focal accents**, 4px SVG grid,
     and the Accessible SVG contract `<title>` + `<desc>`). For topological bug
     fixes or refactors, prefer the **Architecture Delta** (`Before · Changes ·
     After`) pattern.
   - At least **one X-vs-Y comparison table** (comparing alternatives, before/after,
     or commonly confused concepts).
   - Deep technical details, math derivations, or edge cases tucked inside clean
     `<details>` disclosures so the main track stays scannable.
4. **Verification Ledger (`data-mxplain="verification"`)**:
   A compact footer ledger listing the source basis, epistemic badges used
   (`Verified`, `Analogy`, `Computed`), and the outcome of the `mxplain-verify` gate.

Do **not** add classroom quizzes or self-test questionnaires unless the user explicitly asks for them.

### 3. Build the Self-Contained HTML
Read [design-system.md](./references/design-system.md) and
[interactive-patterns.md](./references/interactive-patterns.md), and start from
[starter-template.html](./assets/starter-template.html).

Non-negotiable technical constraints:
- **Single self-contained file:** Inline `<style>` and inline `<script>`. Zero
  external JS/CSS CDNs, zero external webfont requests (use the crisp system
  technical font stack so it loads instantly offline).
- **Fixed technical-minimalist aesthetic:** Full-width responsive app shell with
  a sticky vertical sidebar on desktop (collapsing cleanly to a compact
  horizontal top bar on mobile), crisp 1px borders, neutral surface scale, one
  purposeful technical accent color, light and dark theme toggle (respecting
  `prefers-color-scheme`), generous whitespace, tabular numbers
  (`font-variant-numeric: tabular-nums`), visible `:focus-visible` outlines,
  `forced-colors` safety, and `@media (prefers-reduced-motion: reduce)`.
- **ADHD rhythm:** Keep every `<p>` block under 75 words (ideally 25–55 words).
  Never ship a wall of text. One idea per block, clear scannable subheadings,
  sticky reading progress indicator, and jump links to all 3 layers.
- **Isolated interactive JS:** Wrap each interactive widget in its own IIFE
  `(() => { ... })();`, compute real outputs from the actual equations/rules
  (never fake hardcoded animations that contradict the prose), and ensure full
  keyboard accessibility.

When motion or a spatial model makes the mechanism easier to understand, add a
compatible standalone Visualize Studio scene using `scripts/embed_visualize.py`.
Place `<!-- mxplain-visualize:demo -->` next to the native figure in the mechanism
section. Keep the native figure usable with reduced motion. Verify the player
with `scripts/check_visualize.py` in offline Chrome and compare the simulated states
with independent sources or calculations. Node.js is required for embedded
JavaScript checks. The browser check uses Python Playwright and local Chrome.
Use the native figure when Visualize is optional and its runtime is unavailable.
If the user requires Visualize, ask before choosing another renderer.

Save the file in the workspace with a clean kebab-case filename (e.g.,
`<topic>-explainer.html` or the path the user requested).

### 4. Mandatory Anti-Hallucination Gate
**Never skip this step.** Run [mxplain-verify](../mxplain-verify/SKILL.md) on the
HTML file you just wrote:
- Verify every factual claim, number, formula, quote, and code reference.
- Verify that every interactive JS calculation matches the prose and real math.
- Verify every analogy is explicitly labeled and states its limit.
- Fix or remove every failed claim and stamp the Verification Ledger in the HTML.

### 5. Mandatory Natural Prose Pass (De-AI + ADHD Rhythm)
Read [prose-humanize.md](./references/prose-humanize.md) and polish the visible
prose (`<p>`, `<summary>`, headings, live captions) **without altering verified
facts, numbers, formulas, code, caveats, or HTML structure**:
- Strip AI writing tells (puffery, trailing participial/gerund riders, copula
  avoidance, em-dash connectors, burocratese, meta-commentary, bold spam).
- Keep paragraphs short and scannable for ADHD readers while varying sentence
  rhythm so the page reads as written by a real engineer, not a chatbot.
- Run the 5-point fidelity check (entities/numbers, negations, modality,
  conditions/order, verbatim quotes) before moving on.

### 6. Automated Structural Validation
Run the bundled zero-dependency Python validator (resolve `./scripts/validate_explainer.py`
relative to this skill's directory):

```bash
python scripts/validate_explainer.py <output-file.html>
```

Fix every reported `ERROR` (and address meaningful `WARN` findings) until the
validator exits with code `0`.

### 7. Delivery
Give the user:
1. The clickable path to the generated HTML file (ready to open in any browser).
2. A one-line summary of the interactive widgets, the `mxplain-verify` verdict,
   and prose-pass status.
