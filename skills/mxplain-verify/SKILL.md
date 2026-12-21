---
name: mxplain-verify
description: >-
  Run a rigorous claim-by-claim anti-hallucination fact-check on an HTML
  explainer (or draft article) against primary sources, source code, or direct
  computation. Detects fabricated numbers, broken formulas, mismatched interactive
  JS simulations, misquoted code, and analogies disguised as facts, then repairs
  or cuts every unsupported claim and stamps a verification ledger. Use after
  generating any explainer with `mxplain` or `mxplain-codebase`, or standalone
  whenever the user asks to fact-check or audit an existing explainer.
license: MIT
compatibility: >-
  Works standalone or as the mandatory final quality gate for `mxplain` and
  `mxplain-codebase`. Compatible with Antigravity, Claude Code, Gemini CLI,
  Codex, Cursor, and Agent Skills hosts.
metadata:
  plugin: mxplain
  version: "0.0.1"
---

# MXplain Verify — Anti-Hallucination Quality Gate

An explainer that reads smoothly while teaching something wrong is worse than no
explainer at all. This skill audits every checkable claim in an explainer before it
reaches the reader.

Read [verification-rubric.md](./references/verification-rubric.md) for severity
tiers, epistemic tags, and repair rules.

## Core Invariants

1. **Zero unverified factual claims ship.** Every checkable fact is either
   **Verified** against a primary source / real code / direct computation, **Fixed**
   to match the evidence, or **Cut**.
2. **Analogies are never facts.** Every intuitive metaphor must be explicitly marked
   as an analogy and include a one-line boundary stating where the analogy stops
   holding.
3. **Simulation parity is mandatory.** If an interactive HTML widget computes
   numbers, curves, probabilities, or state transitions in JavaScript, verify the JS
   implementation against the actual formula or algorithm — not just the prose.
4. **Never verify from vibes.** If a source file, URL, or codebase exists, re-read
   it directly. If a calculation is claimed, run the math (in Python or by exact
   arithmetic) to confirm every displayed digit.

## Audit Workflow

### Step 1: Extract the Claim Inventory
Read the entire HTML explainer (prose, tables, SVG labels, and `<script>`
simulation logic) and extract every checkable item into 4 buckets:
1. **Factual & Historical Claims** (dates, authors, paper titles, definitions, specs)
2. **Numbers, Formulas & Worked Examples** (equations, toy calculations, complexity bounds)
3. **Interactive JS Logic** (do sliders/steppers compute the true formula or fake it?)
4. **Codebase References** (file paths, symbol names, line numbers, snippets, control flow)

### Step 2: Verify Against Ground Truth
Check each item using the highest-authority source available:
- **Codebase explainer:** Re-read the exact files and line ranges in the workspace.
  Verify verbatim snippets character-for-character and confirm branch conditions.
- **Document / Paper / Article explainer:** Compare against the original file, PDF,
  or URL. Check that paraphrasing did not invert a caveat, scope limit, or result.
- **General technical concept:** Check canonical primary specifications (RFCs,
  official docs, original papers) and run Python to double-check every worked
  arithmetic example and interactive widget output.
- **Embedded Visualize Studio:** Inspect the embedded HTML and the simulation
  code. Compare representative and boundary state transitions with an
  independent trace, then run `../mxplain/scripts/check_visualize.py` against
  the explainer. Browser success and matching model evidence are both required
  for a passing audit.

Classify every item:
- `VERIFIED` — matches primary source, real code, or exact computation.
- `FIXED` — had an inaccuracy, stale line number, overstatement, or math drift;
  corrected in the HTML file.
- `CUT` — could not be grounded in any verifiable source and was removed rather
  than left as speculation.
- `ANALOGY_TAGGED` — pedagogical simplification explicitly marked as analogy with
  its breakdown limit stated.
- `UNVERIFIABLE` — source is offline/unavailable; explicitly flagged to the user
  instead of stamped as verified (never hide an unchecked claim).

### Step 3: Repair In Place
Apply fixes directly to the HTML file:
- Fix factual errors, wrong formulas, and drifted JS widget math.
- Replace vague absolute claims (*"always"*, *"10x faster"*) with accurate scoped
  statements or cut unsupported numbers.
- Remove any leftover `[UNVERIFIED]`, `TODO`, or placeholder text.
- Update the HTML's Verification Ledger (`data-mxplain="verification"`) with:
  - Verification status (`Verified` or `Partial — see notes`)
  - Primary sources / files checked
  - Counts (`Verified`, `Fixed`, `Cut`, `Unverifiable`)
  - Audit date

### Step 4: Re-Validate and Report
If the explainer was edited during repair:
1. Re-run the HTML validator (resolve `../mxplain/scripts/validate_explainer.py`
   relative to this skill's directory, if available) to guarantee fixes broke
   neither HTML structure nor JS syntax.
2. Output a concise **Verification Ledger** table in chat summarizing:
   - Verdict (`PASS` / `PASS WITH FIXES` / `NEEDS SOURCE`)
   - Total claims audited (`Verified`, `Fixed`, `Cut`, `Unverifiable`)
   - Specific items fixed or cut (one line each, max 5 visible unless asked for full log).
