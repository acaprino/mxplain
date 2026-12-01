---
id: explainer-verify
role: quality-gate
when: —
after: []
reads: ["explainer_html", "codebase_trace"]
outputs: ["verification_ledger"]
checks: ["claims_audited_against_truth", "simulation_math_parity", "analogies_and_limits_tagged", "repaired_and_revalidated"]
check_conditions: {"simulation_math_parity":"The audited explainer contains worked arithmetic or interactive JavaScript calculations."}
intents: [{"id":"mxplain.verify-explainer","description":"Run a claim-by-claim anti-hallucination audit on a newly generated or existing HTML explainer against primary sources, source code, or direct computation, repairing or cutting unsupported claims and stamping the Verification Ledger.","excludes":["Authoring a brand-new HTML explainer from scratch when no draft exists"]}]
tools: [{"name":"file-read","purpose":"Read the HTML explainer, primary source documents, and real workspace code files to verify every claim verbatim","required":true},{"name":"file-write","purpose":"Repair inaccuracies, remove unsupported claims, and stamp the Verification Ledger in place in the HTML file","required":true},{"name":"shell-exec","purpose":"Run Python arithmetic parity checks and re-run validate_explainer.py after any edit","required":true}]
hooks: []
conflicts: []
---

# Explainer Anti-Hallucination Verification Gate

Audit every factual claim, formula, interactive JS simulation, analogy, and code reference in an HTML explainer against primary sources, real code, or direct computation; repair or cut every unsupported claim before delivery.

## Behavior

1. Open `<package_root>/scripts/mxplain-skills/skills/mxplain-verify/SKILL.source.md` and `<package_root>/scripts/mxplain-skills/skills/mxplain-verify/references/verification-rubric.md`.
2. Read the entire target HTML file (from `recorded_outputs.explainer_html` or the user-supplied path) including prose, tables, SVG labels, and inline `<script>` logic. Extract every checkable item into 4 buckets: Factual/Historical Claims, Numbers/Formulas/Worked Examples, Interactive JS Logic, and Codebase References.
3. Verify against ground truth — never from memory:
   - Re-read real workspace files (`file:line`, verbatim snippets, branch conditions) for codebase explainers.
   - Compare against primary documents/URLs/specs to verify caveats and scope limits were not inverted.
   - Run exact Python arithmetic on at least 2 concrete states (including extreme slider positions) to confirm JS widget math parity and absence of `NaN`/`Infinity`.
4. Classify each item as `VERIFIED`, `FIXED`, `CUT`, `ANALOGY_TAGGED`, or `UNVERIFIABLE` (never stamp unchecked claims as verified). Repair Critical and Moderate findings in place, strip `[UNVERIFIED]`/`TODO` placeholders, ensure every metaphor has an `Analogy` badge + breakdown limit, and stamp `data-mxplain="verification"` with status, sources, counts, and audit date.
5. Whenever the HTML was edited, run `<package_root>/scripts/mxplain-skills/skills/mxplain/references/prose-humanize.md` 5-point fidelity check on edited prose and re-run:
   `python "<package_root>/scripts/mxplain-skills/skills/mxplain/scripts/validate_explainer.py" <explainer.html>`
   until exit code `0`. Report a concise Verification Ledger (`PASS`, `PASS WITH FIXES`, or `NEEDS SOURCE`).

## Output handoff

Return `verification_ledger` as a JSON string with the verdict (`PASS`, `PASS WITH FIXES`, or `NEEDS SOURCE`), counts (`verified`, `fixed`, `cut`, `unverifiable`), sources checked, and repaired items. For a mapped step, submit via the coordinator's `step` or `record` command; never edit `<state_dir>/map.md` or `<state_dir>/state.json` directly.

## Checks

- `claims_audited_against_truth`: Every checkable factual claim, citation, and code reference was audited against primary sources or real workspace files and classified (`VERIFIED`, `FIXED`, `CUT`, `UNVERIFIABLE`).
- `simulation_math_parity`: Worked numbers and interactive JS widget calculations were verified via Python or exact arithmetic across >=2 concrete states including edge inputs.
- `analogies_and_limits_tagged`: Every intuitive metaphor is tagged `Analogy` and explicitly states where it breaks down.
- `repaired_and_revalidated`: All Critical/Moderate defects were fixed or cut, `data-mxplain="verification"` is stamped, and `validate_explainer.py` exits with code `0`.

## Sources

Source: mxplain-skills (`https://github.com/acaprino/mxplain`, pinned release `v0.0.1`, commit `d0055c7ed6bab9fd22c14fc3382ab3d11d3573bc`, MIT).
- Selected paths: `skills/mxplain-verify/SKILL.md` (`SKILL.source.md`), `skills/mxplain-verify/references/verification-rubric.md`, plus `skills/mxplain/scripts/validate_explainer.py` and `skills/mxplain/references/prose-humanize.md` for post-repair revalidation.
- Relations: complementary quality gate paired after `html-explainer` (`reads: ["explainer_html", "codebase_trace"]`) and also runnable standalone on existing HTML explainers; beside `text-humanize` (audits factual/math/code accuracy rather than rewriting standalone prose). Source paths: `skills/mxplain-verify/SKILL.md` Steps 1–4.
