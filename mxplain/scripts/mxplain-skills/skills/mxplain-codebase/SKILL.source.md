---
name: mxplain-codebase
description: >-
  Explain a software repository's architecture or trace a single execution
  mechanism in source code as a verified, technical-minimalist interactive HTML
  page. Grounds every claim, diagram, and state transition in real file paths,
  symbol names, and line ranges, then hands off to `mxplain` for HTML assembly
  and `mxplain-verify` for claim-by-claim source verification. Use whenever the
  user asks to explain a codebase, repo, module, call flow, or how a specific
  code mechanism works.
license: MIT
compatibility: >-
  Companion skill to `mxplain` and `mxplain-verify`. Requires read access to
  the target repository. Works across Antigravity, Claude Code, Gemini CLI,
  Codex, Cursor, and Agent Skills hosts.
metadata:
  plugin: mxplain
  version: "0.0.1"
---

# MXplain Codebase — Grounded Code Explainer

Explain real software systems without drowning the reader in directory listings or
invented architecture diagrams. Every box, arrow, and claim must map to real code
you actually read.

**Language rule:** Write the final HTML explainer in the same language as the
user's request.

## Step 1: Choose Scope (Bug Fix / Change vs. Single Mechanism vs. Overview)

Decide which of the three shapes fits the request (if genuinely ambiguous, ask one
short question before reading the entire repo):

1. **Bug Fix / Diff / Feature Change (Vibecoding Default)** — *"Explain this bug
   fix"*, *"What did this commit/PR change and why?"*, *"Why did X break?"*
   Start from the **impacted user-facing feature**, trace the **symptom -> root
   cause -> fix** across the exact changed files (`git diff` / working tree), and
   state the blast radius (what else shares this path vs. what is untouched).
2. **Page / Feature / Library Mechanism** — *"How does this page work?"*, *"How
   does this feature / library integration / auth middleware work?"*
   Start from the user-visible screen, API contract, or problem the library solves
   in this repo, then trace one concrete interaction or call from entry point to
   final state/output.
3. **System Overview** — *"How is this repo organized? How do requests flow end
   to end?"*
   Map the 3–6 real top-level subsystems, entry points, data boundaries, and one
   concrete end-to-end happy-path trace.

## Step 2: Grounded Code Investigation

Read [code-tracing.md](./references/code-tracing.md) before mapping the code.

Hard rules:
- **Read before naming:** Never guess what a file or function does from its name.
  Open the file and verify its real signature, branches, and error paths.
- **Anchor every claim:** Record exact `path/to/file.ext:L10-L42` ranges and exact
  symbol names for every step in your trace.
- **Find the real state & failure edges:** Note where state mutates, where caches
  or locks live, and what happens on invalid input or failure — not just the happy path.
- **Extract one real toy input:** Pick a tiny, concrete input (an actual HTTP
  request, CLI call, AST node, or DB row) and trace its exact values at each hop.

## Step 3: Map Code into the 3 MXplain Layers

Follow [mxplain](../mxplain/SKILL.md) and its references to assemble the single-file
technical-minimalist HTML page:

1. **Layer 1 (`tldr`)**: 2-line plain summary + mandatory **Context & Impact
   Strip (`data-mxplain="context"`)** naming:
   - *Impacted feature / product reality* (what user behavior or flow this affects)
   - *Why it happens / root cause* (for bug fixes: exact symptom -> root cause)
   - *Blast radius / scope* (what changed or is covered vs. what stays untouched)
   Plus collapsible prerequisites (language, runtime, key dependencies).
2. **Layer 2 (`analogy`)**: Trace the **single concrete toy input** (for bug
   fixes: exact failing input *Before* vs. working result *After*) through the
   real pipeline *before* showing class hierarchies or abstractions. If you use a
   real-world analogy, tag it `Analogy` and note where the real code differs.
3. **Layer 3 (`mechanism`)**:
   - **Interactive Execution Stepper or Architecture Delta (Inline SVG):** Follow
     [interactive-patterns.md](../mxplain/references/interactive-patterns.md)
     (4px SVG grid, max 9 nodes / 12 arrows, rounded orthogonal connectors drawn
     before boxes, 1–2 focal accents, zero Mermaid dumps, Accessible SVG
     `<title>` + `<desc>`). Use **Before · Change Ledger · After** Architecture
     Delta when a bug fix or refactor changes topology, or an interactive hop
     stepper showing real `file:line` badges, payloads, and verbatim micro-snippets
     (6–15 lines max).
   - **X-vs-Y Architecture / Impact Table:** Compare Before vs. After (for bug
     fixes) or real design trade-offs found in the code (e.g., Cache Hit vs. Miss,
     Module A vs. Module B) — strictly grounded in the repo.
   - **Failure & Regression Disclosures (`<details>`):** Real error branches,
     guards, callers sharing the same path, or manual verification steps.

## Step 4: Mandatory Verification, Prose Polish & Validation

1. Run [mxplain-verify](../mxplain-verify/SKILL.md) in **Codebase Verification Mode**:
   re-open referenced files to confirm every file path, symbol name, line number,
   code snippet, and control-flow edge actually matches the current repository state.
2. Run the natural prose pass from
   [prose-humanize.md](../mxplain/references/prose-humanize.md) on visible prose
   only — removing AI tells and burocratese while keeping every `file:line`,
   symbol, snippet, and caveat verbatim.
3. Run the HTML structural validator (resolve the script path relative to this skill's directory):
   ```bash
   python ../mxplain/scripts/validate_explainer.py <output-file.html>
   ```
4. Fix every error before returning the clickable HTML path and verification summary.
