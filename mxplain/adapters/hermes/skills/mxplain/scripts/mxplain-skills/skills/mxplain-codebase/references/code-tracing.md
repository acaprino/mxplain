# Grounded Code Tracing Playbook

Use this playbook during `mxplain-codebase` intake so every architectural diagram,
execution trace, and code quote mirrors the real repository.

## 1. Two-Pass Exploration

### Pass A — Orient Product Context & Boundaries (2–5 minutes)
1. Identify the **user-visible feature or product flow** this code serves (e.g.,
   auth refresh, PDF export, webhook retry) before reading helper files.
2. For a **bug fix or code change**, inspect `git diff` / changed files first and
   record: (a) what user action triggered the bug, (b) the exact broken invariant
   (root cause), (c) what changed, and (d) all callers sharing that code path
   (blast radius).
3. For a **repo overview or mechanism**, list top-level directories, manifest
   files (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`), and real
   entry points (CLI `main`, HTTP router, event consumer, exported API). Ignore
   generated folders (`dist/`, `build/`, `node_modules/`, lockfiles).

### Pass B — Trace One Concrete Path
Pick a single concrete input and walk it hop by hop through actual files:
- Record for each hop:
  - `Hop #` and plain-language role
  - Exact file path and line range (`src/auth/verify.ts:L42-L61`)
  - Exact symbol name (`verifySessionToken`)
  - Input shape -> output shape
  - State mutated (DB write, cache update, file write, network call)
  - Failure branch (what throws, returns null, or retries)

## 2. Anti-Hallucination Rules for Code Explainers

1. **Never infer behavior from a filename.** A file named `cache.py` might be a
   no-op stub or a Redis wrapper; open and read it.
2. **Verbatim micro-snippets only.** Every code block shown in HTML must be copied
   verbatim from the file (6–15 lines max, trimmed with explicit `// ...` or
   `# ...` markers if skipping irrelevant lines) and paired with its exact
   `file:line` badge.
3. **Separate observed facts from inferred intent.** If a comment or ADR states
   *why* a choice was made, cite it; if the code doesn't say why, describe what
   the code *does* without inventing author motives.
4. **Show the failure edge.** A diagram that only shows the happy path teaches a
   fragile mental model. Include at least one real error/guard path observed in code.

## 3. Recommended Interactive Widget for Codebases

Build an **Interactive Execution Stepper**:
- Top SVG architecture strip showing 4–7 real modules connected by directional arrows.
- `Prev` / `Next` buttons + clickable step pills (`Step 1` .. `Step N`) + optional
  `Happy path` / `Error path` toggle.
- Clicking any step:
  1. Highlights the active module node and incoming edge in SVG.
  2. Displays the exact `file:line` badge and symbol name.
  3. Shows the transformed concrete toy payload at that exact step.
  4. Displays the concise verbatim code excerpt responsible for that step.
