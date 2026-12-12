---
id: explainer-verify
role: quality-gate
when: —
after: []
reads: ["explainer_html", "codebase_trace"]
outputs: ["verification_ledger"]
checks: ["claims_audited_against_truth", "simulation_math_parity", "analogies_and_limits_tagged", "repaired_and_revalidated"]
check_conditions: {"simulation_math_parity":"The audited explainer contains worked arithmetic, interactive calculations, or a simulation with state transitions."}
intents: [{"id":"mxplain.verify-explainer","description":"Run a claim-by-claim anti-hallucination audit on a newly generated or existing HTML explainer against primary sources, source code, or direct computation, repairing or cutting unsupported claims and stamping the Verification Ledger. When creation of a separate explainer depends on this audit passing, route only this audit first and classify the new explainer only after recording PASS or PASS WITH FIXES for the requested artifact with evidence for every applicable check. Starts also from the symptom on an existing explainer: numbers or worked examples that do not add up, a simulation showing NaN or impossible values, a statement the source never made, or file and line citations that do not match the code.","excludes":["Authoring a brand-new HTML explainer from scratch when no draft exists"]}]
tools: [{"name":"file-read","purpose":"Read the HTML explainer, primary source documents, and real workspace code files to verify every claim verbatim","required":true},{"name":"file-write","purpose":"Repair inaccuracies, remove unsupported claims, and stamp the Verification Ledger in place in the HTML file","required":true},{"name":"shell-exec","purpose":"Run Python arithmetic parity checks and re-run validate_explainer.py after any edit","required":true}]
hooks: []
conflicts: []
resumable: true
---

# Explainer Anti-Hallucination Verification Gate

Audit every factual claim, formula, interactive JS simulation, analogy, and code reference in an HTML explainer against primary sources, real code, or direct computation; repair or cut every unsupported claim before delivery.

## Behavior

Use the current HTML file and its exact path. Submit the ledger and checks together. When blocked, correct the evidence and retry the same step. A prior page's digest cannot attest to this one.

1. Open `<package_root>/scripts/mxplain-skills/skills/mxplain-verify/SKILL.source.md` and `<package_root>/scripts/mxplain-skills/skills/mxplain-verify/references/verification-rubric.md`.
2. Read the HTML at the path named in the current request. For the explainer created by the current workflow, use `recorded_outputs.explainer_html`. Read its prose, tables, SVG labels, and inline `<script>` logic, including the HTML and JavaScript inside any embedded simulation. Extract every checkable item into 4 buckets: Factual/Historical Claims, Numbers/Formulas/Worked Examples, Interactive JS Logic, and Codebase References.
3. Verify against ground truth — never from memory:
   - Re-read real workspace files (`file:line`, verbatim snippets, branch conditions) for codebase explainers.
   - Compare against primary documents/URLs/specs to verify caveats and scope limits were not inverted.
   - Run independent arithmetic on at least 2 concrete states (including extreme slider positions) to confirm widget math parity and absence of `NaN`/`Infinity`. For a discrete simulation, compare the rendered state sequence with a trace derived independently from the reference, including a representative transition and a boundary input.
4. Classify each item as `VERIFIED`, `FIXED`, `CUT`, `ANALOGY_TAGGED`, or `UNVERIFIABLE` (never stamp unchecked claims as verified). Repair Critical and Moderate findings in place, strip `[UNVERIFIED]`/`TODO` placeholders, ensure every metaphor has an `Analogy` badge + breakdown limit, and stamp `data-mxplain="verification"` with status, sources, counts, and audit date.
5. Whenever the HTML was edited, run `<package_root>/scripts/mxplain-skills/skills/mxplain/references/prose-humanize.md` 5-point fidelity check on edited prose and re-run:
   `python "<package_root>/capabilities/assets/validate_explainer.py" <explainer.html>`
   until exit code `0`. Report a concise Verification Ledger (`PASS`, `PASS WITH FIXES`, or `NEEDS SOURCE`).

6. For an embedded Studio player, run `python "<package_root>/capabilities/assets/check_visualize.py" <explainer.html>`. Record the offline browser result alongside the independent scenario and state checks. The coordinator repeats the structural and browser checks before accepting a passing ledger.
7. When a separate explainer depends on this audit passing, record the verdict for the requested HTML first. Continue by classifying the new explainer only with `PASS` or `PASS WITH FIXES` and evidence for every applicable check. Surface any unresolved audit findings before continuing.

## Output handoff

Return `verification_ledger` as JSON `{"html_path": "...", "verdict": "PASS|PASS WITH FIXES|NEEDS SOURCE", "counts": {"verified": 0, "fixed": 0, "cut": 0, "unverifiable": 0}, "sources_checked": ["..."], "repaired_items": []}`. Submit the ledger and the check results together using the coordinator's `step` command. A blocked audit keeps the current step active. Report the reason, then retry after the evidence or artifact is corrected. The coordinator binds a passing audit of a generated explainer to its exact path and verified content. Never edit `<state_dir>/map.md` or `<state_dir>/state.json` directly.

## Checks

- `claims_audited_against_truth`: Every checkable factual claim, citation, and code reference was audited against primary sources or real workspace files and classified (`VERIFIED`, `FIXED`, `CUT`, `UNVERIFIABLE`).
- `simulation_math_parity`: Worked numbers and interactive calculations match independent arithmetic across at least 2 states including edge inputs. Discrete simulations match a reference-derived state sequence at representative and boundary transitions.
- `analogies_and_limits_tagged`: Every intuitive metaphor is tagged `Analogy` and explicitly states where it breaks down.
- `repaired_and_revalidated`: All Critical/Moderate defects were fixed or cut, `data-mxplain="verification"` is stamped, and `validate_explainer.py` exits with code `0`.

## Sources

Source: mxplain-skills (`https://github.com/acaprino/mxplain`, pinned release `v0.0.1`, commit `d0055c7ed6bab9fd22c14fc3382ab3d11d3573bc`, MIT).
- Selected paths: `skills/mxplain-verify/SKILL.md` (`SKILL.source.md`), `skills/mxplain-verify/references/verification-rubric.md`, plus `skills/mxplain/scripts/validate_explainer.py` and `skills/mxplain/references/prose-humanize.md` for post-repair revalidation.
- Relations: complementary quality gate paired after `html-explainer` (`reads: ["explainer_html", "codebase_trace"]`) and also runnable standalone on existing HTML explainers. Source paths: `skills/mxplain-verify/SKILL.md` Steps 1–4.
