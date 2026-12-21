# Pedagogy & ADHD Cognitive Rhythm

This guide defines how `mxplain` orders and chunks technical explanations so a
reader with low patience or working-memory limits can build a rock-solid mental
model without losing depth, precision, or tokens on classroom quizzes.

## 1. The 3-Layer Feynman Progression

Every explainer follows three explicit layers (`data-layer="..."`), ordered for
**comprehension**, never by the source document's original table of contents.

### Layer 1 — Context & 2-Line Core (`data-layer="tldr"`)
- **Goal:** Orient a vibecoding or busy reader in 10 seconds *before* diving into
  implementation details or theory. Never start in a vacuum.
- **Contents:**
  1. A **2-sentence core summary** in plain words (what it is or what changed + why).
  2. **Context & Impact Strip (`data-mxplain="context"`)** — 3 compact,
     side-by-side cards answering:
     - **What it touches (Reality / Feature):** Which product feature, user flow,
       or real-world domain this belongs to (e.g., *"Checkout payment retry"*,
       *"How an LLM links pronouns across long prompts"*).
     - **Why it happens (Problem / Root Cause):** What broke, why it happened, or
       what bottleneck forced this design to exist.
     - **Scope & Blast Radius:** What this fix/explanation covers and what stays
       untouched or out of scope.
  3. **Skippable Prerequisites** inside a closed `<details>` block: 2–4 concise
     prerequisite concepts for beginners, invisible unless clicked so experienced
     readers never wade through basics.

### Layer 2 — Concrete Example & Analogy (`data-layer="analogy"`)
- **Rule: Concrete BEFORE abstract.** Show a tiny, tangible toy example with
  real numbers, strings, or steps *before* introducing formulas, formal jargon,
  or general notation.
- **Analogy discipline:**
  - Tag every intuitive metaphor with the `[Analogy]` epistemic badge.
  - Follow every analogy with a crisp **"Where this analogy breaks"** callout
    (1–2 sentences) so the reader never mistakes the metaphor for reality.

### Layer 3 — Real Mechanism & Visual Walkthrough (`data-layer="mechanism"`)
- **Goal:** Replace the analogy with how the system *actually* works.
- **Required elements:**
  1. **Step-by-step decomposition:** Numbered micro-steps (3–6 steps max). Each
     step states *input -> transformation -> output*.
  2. **Operable Visual Figure(s):** At least one interactive SVG or Canvas widget
     where the reader manipulates a parameter, selects an input, or steps through
     stages and sees real computed state change immediately.
  3. **X-vs-Y Comparison Table:** Contrast the mechanism with its nearest
     alternative, predecessor, or commonly confused concept (e.g., *Self-Attention
     vs RNN*, *B-Tree vs Hash Index*, *TCP vs UDP*). Keep cells scannable (under
     12 words per cell).
  4. **Collapsible Deep Dives (`<details>`):** Put full math derivations, formal
     proofs, edge cases, and implementation gotchas inside `<details>` panels.
     Nothing important is omitted, yet the main reading spine stays clean.

## 2. ADHD Writing & Layout Constraints

*Grounded in how an ADHD brain actually reads (`ayghri/i-have-adhd`): small
working memory, high friction to start, sensitivity to clutter, and need for
visible concrete anchors.*

1. **Zero walls of text:** Target **25–55 words per `<p>`** (soft ceiling: 75
   words flagged as validator warning; hard ceiling: 110 words flagged as error).
   Split dense explanations into a short lead sentence + a visual or compact table.
2. **Cap visible working sets to <= 5 items:** Keep step tiles, context cards,
   bullet groups, and comparison rows to 3–5 visible items ranked by importance.
   Tuck secondary edge cases or extra details inside collapsible `<details>`.
3. **Zero working-memory tax:** Anything off screen is forgotten. Never write
   *"as we saw above in Equation 2"*. Repeat the tiny symbol or a 4-word inline
   reminder right where it is used.
4. **Number bounded steps (one action per step):** Never cram two *"and then"*
   transformations into a single step tile. Each step states one bounded
   `input -> transformation -> output`.
5. **Matter-of-fact tone for bugs & errors:** State exact **symptom -> cause ->
   fix** cleanly without drama or filler (*"Unfortunately"*, *"Uh oh"*).
6. **Literal language, zero empty hedging:** Replace figurative idioms with the
   literal technical mechanism. Delete empty hedges (*"perhaps"*, *"might
   possibly"*), while always keeping real technical caveats and scope limits.
7. **Visible progress & escape hatches:** Sticky top progress bar + 3 numbered
   jump links (`01 Context`, `02 Example`, `03 Mechanism`) show position at a
   glance.
8. **No filler prose & no school quizzes:** Cut throat-clearing openers (*"In
   today's fast-paced world..."*, *"Let's dive in!"*) and never tack on
   end-of-page multiple-choice quizzes unless explicitly requested.
9. **Epistemic honesty badges:** Mark cards or callouts when helpful with
   `Verified` (grounded in source/math), `Analogy` (pedagogical bridge), or
   `Computed` (live JS calculation from real formulas).
