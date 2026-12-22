---
id: codebase-explainer
role: code-intake
when: —
after: []
outputs: ["codebase_trace"]
checks: ["files_read_before_naming", "anchored_file_lines", "concrete_toy_trace", "failure_edge_captured"]
intents: [{"id":"mxplain.codebase-bugfix","description":"Trace a bug fix, PR, diff or feature change in real source code: the feature it touches, the symptom, the cause, the fix and the other callers of the changed code.","excludes":["Explaining an abstract concept, paper, or external process with no repository code","Standalone fact-checking of an already written HTML explainer"]},{"id":"mxplain.codebase-mechanism","description":"Trace a screen, a feature, a library integration or a whole repository step by step through its real source files.","excludes":["Explaining a bug fix diff without mechanism scope","Explaining non-code concepts or papers","Standalone fact-checking of an existing HTML explainer"]}]
intent_checks: {"mxplain.codebase-bugfix":["files_read_before_naming","anchored_file_lines","concrete_toy_trace","failure_edge_captured"],"mxplain.codebase-mechanism":["files_read_before_naming","anchored_file_lines","concrete_toy_trace","failure_edge_captured"]}
tools: [{"name":"file-read","purpose":"Read real repository files, manifests, and git diffs to verify signatures, line ranges, and control flow","required":true},{"name":"code-search","purpose":"Locate callers, shared paths, and blast radius across the workspace","required":true}]
hooks: []
conflicts: []
---

# Codebase trace

Collect from the real code everything an explainer page will say about it.

## Behavior

1. Open `<package_root>/scripts/mxplain-skills/skills/mxplain-codebase/SKILL.source.md` and follow its steps 1 and 2.
   - When `mxplain.codebase-bugfix` → explain a change. Start from what the user saw and the diff.
   - When `mxplain.codebase-mechanism` → explain one mechanism, or a whole system with its three to six real parts.
2. Its step 3 says what each fact is for. The page itself belongs to the next step of this work, `html-explainer`.

## Output handoff

Return `codebase_trace` as JSON `{"scope": "bugfix|mechanism|overview", "impacted_feature": "...", "root_cause": "...|null", "blast_radius": ["..."], "hops": [{"file_line": "path:L1-L2", "symbol": "...", "io": "...", "changes": "...", "on_failure": "..."}], "snippets": [{"file_line": "...", "code": "..."}], "toy_input": "...", "failure_edges": ["..."], "figure": "stepper|two-states"}`. For a mapped step, submit it through the coordinator's `step` or `record` command with the step's `map_id` and `capability` (or `record --direct` for a direct step). Never edit `<state_dir>/map.md` or `<state_dir>/state.json` directly.

## Checks

- `files_read_before_naming`: every file, symbol and branch in the trace was opened and read.
- `anchored_file_lines`: every step and every snippet has its exact path, lines and symbol, and each snippet is a verbatim copy.
- `concrete_toy_trace`: one real input is followed with its values from step to step. For a fix, with the wrong result before and the right one after.
- `failure_edge_captured`: at least one failure seen in the code is followed to its end.

## Sources

Source: mxplain-skills (`https://github.com/acaprino/mxplain`, commit `879a959e022dd7a7e0bbb58c9aa7c0abf9cd78a2`, MIT).
- Selected paths: `skills/mxplain-codebase/SKILL.md` (packaged as `SKILL.source.md`).
- Coexistence adaptation: the source goes on to build the page. Here the trace is an output of its own, so that `html-explainer` writes from it and `explainer-verify` checks against it.
- Relations: comes before `html-explainer` when the subject is code.
