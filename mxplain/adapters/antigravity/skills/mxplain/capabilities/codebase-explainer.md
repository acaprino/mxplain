---
id: codebase-explainer
role: code-intake
when: —
after: []
outputs: ["codebase_trace"]
checks: ["files_read_before_naming", "anchored_file_lines", "concrete_toy_trace", "failure_edge_captured"]
intents: [{"id":"mxplain.codebase-bugfix","description":"Trace a bug fix, PR/diff, or feature change in real source code from impacted user feature through symptom, root cause, fix, and blast radius.","excludes":["Explaining an abstract concept, paper, or external process with no repository code","Standalone fact-checking of an already written HTML explainer"]},{"id":"mxplain.codebase-mechanism","description":"Trace a single page, feature, library integration, or repository architecture overview hop by hop through real source files.","excludes":["Explaining a bug fix diff without mechanism scope","Explaining non-code concepts or papers","Standalone fact-checking of an existing HTML explainer"]}]
intent_checks: {"mxplain.codebase-bugfix":["files_read_before_naming","anchored_file_lines","concrete_toy_trace","failure_edge_captured"],"mxplain.codebase-mechanism":["files_read_before_naming","anchored_file_lines","concrete_toy_trace","failure_edge_captured"]}
tools: [{"name":"file-read","purpose":"Read real repository files, manifests, and git diffs to verify signatures, line ranges, and control flow","required":true},{"name":"code-search","purpose":"Locate callers, shared paths, and blast radius across the workspace","required":true}]
hooks: []
conflicts: []
---

# Codebase Explainer Intake

Trace real repositories, diffs, and execution paths so downstream HTML assembly has grounded `file:line` anchors, verbatim micro-snippets, and real failure edges.

## Behavior

1. Open `<package_root>/scripts/mxplain-skills/skills/mxplain-codebase/SKILL.source.md` and `<package_root>/scripts/mxplain-skills/skills/mxplain-codebase/references/code-tracing.md` for the complete two-pass procedure and anti-hallucination code rules.
2. Choose scope by intent:
   - When `mxplain.codebase-bugfix` → **Bug Fix / Diff / Feature Change** (inspect `git diff` / changed files, symptom -> root cause -> fix, blast radius, Architecture Delta).
   - When `mxplain.codebase-mechanism` → **Page / Feature / Library Mechanism** or **System Overview** (3–6 real top-level subsystems, hop-by-hop call flow, Interactive Execution Stepper).
   Ask one short question only if genuinely ambiguous.
3. **Pass A (Context & Boundaries):** Identify the user-visible feature or flow first. For bug fixes, inspect `git diff` / changed files and capture symptom -> root cause -> fix and all callers sharing the path (blast radius). Ignore generated folders (`dist/`, `build/`, `node_modules/`, lockfiles).
4. **Pass B (Concrete Trace):** Never guess behavior from filenames. Open every referenced file and trace one tiny real toy input hop by hop: exact `path:Lstart-Lend`, exact symbol name, input -> output shape, state mutations, and at least one real error/guard path.
5. Capture verbatim micro-snippets (6–15 lines max, trimmed with explicit `// ...` or `# ...` markers) and separate observed code facts from inferred intent. Recommend either an **Architecture Delta** (`Before · Changes · After`) for topological changes or an **Interactive Execution Stepper** for call flows.

## Output handoff

Return `codebase_trace` as JSON `{"scope": "bugfix|mechanism|overview", "impacted_feature": "...", "root_cause": "...|null", "blast_radius": ["..."], "hops": [{"file_line": "path:L1-L2", "symbol": "...", "io": "..."}], "snippets": [{"file_line": "...", "code": "..."}], "toy_input": "...", "failure_edges": ["..."], "visual_pattern": "architecture-delta|execution-stepper"}`. For a mapped step, submit it through the coordinator's `step` or `record` command with the step's `map_id` and `capability` (or `record --direct` for a direct step). Never edit `<state_dir>/map.md` or `<state_dir>/state.json` directly.

## Checks

- `files_read_before_naming`: Every file, function, and branch named in `codebase_trace` was opened and read directly from the workspace.
- `anchored_file_lines`: Every hop and verbatim micro-snippet (6–15 lines max) carries verified `path:Lstart-Lend` ranges and exact symbol names.
- `concrete_toy_trace`: One tangible toy input (or failing Before vs. working After input) is traced with concrete values across hops.
- `failure_edge_captured`: At least one real error, guard, retry, or state-mutation edge observed in code is recorded alongside the happy path.

## Sources

Source: mxplain-skills (`https://github.com/acaprino/mxplain`, pinned release `v0.0.1`, commit `d0055c7ed6bab9fd22c14fc3382ab3d11d3573bc`, MIT).
- Selected paths: `skills/mxplain-codebase/SKILL.md` (packaged as `SKILL.source.md`), `skills/mxplain-codebase/references/code-tracing.md`.
- Coexistence adaptation: Split code intake (`codebase_trace`) from HTML assembly (`html-explainer`) and verification (`explainer-verify`) so each output has one owner and the three stages compose sequentially in Muro's runtime.
- Relations: subordinate (input stage) to `html-explainer` (`codebase-explainer` runs first via `html-explainer`'s conditional `needs` when explaining code); complementary to `explainer-verify` (supplies `codebase_trace` for Codebase Verification Mode). Source paths: `skills/mxplain-codebase/SKILL.md` Steps 1–4.
