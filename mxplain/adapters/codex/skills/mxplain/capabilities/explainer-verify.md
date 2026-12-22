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
tools: [{"name":"file-read","purpose":"Read the HTML explainer, primary source documents, and real workspace code files to verify every claim verbatim","required":true},{"name":"file-write","purpose":"Correct the page, remove unsupported claims and fill in its verification block","required":true},{"name":"shell-exec","purpose":"Recompute the numbers in Python and build and check the page again after an edit","required":true}]
hooks: []
conflicts: []
resumable: true
---

# Claim check of an explainer

Check every claim of an HTML explainer against its source, the real code or a calculation of its own, and correct or remove what does not hold.

## Behavior

1. Open `<package_root>/scripts/mxplain-skills/skills/mxplain-verify/SKILL.source.md` and follow it. The scripts it calls are in `<package_root>/scripts/mxplain-skills/skills/mxplain/scripts/`.
2. The page is the one named in the request. For a page made in this work it is the `html_path` in `recorded_outputs.explainer_html`. Include the HTML and the JavaScript of an embedded scene.
3. For a figure that goes through states, derive the sequence from the reference on your own and compare it with the page at one ordinary step and one at the limit.
4. When a separate explainer depends on this audit, record the verdict of the requested page first, and go on to classify the new page only with `PASS` or `PASS WITH FIXES` and evidence for every check that applies. Tell the user what is still open before going on.

## Output handoff

Return `verification_ledger` as JSON `{"html_path": "...", "verdict": "PASS|PASS WITH FIXES|NEEDS SOURCE", "counts": {"verified": 0, "fixed": 0, "cut": 0, "unverifiable": 0}, "sources_checked": ["..."], "repaired_items": []}`. Submit it together with the checks, through the coordinator's `step` command. The coordinator builds its own check of the file, and of an embedded scene in the browser, then binds the verdict to the path and the content of the page. When it answers `blocked`, this step stays open: correct the page or find the source, then submit again. The outcome of another page never counts for this one. Never edit `<state_dir>/map.md` or `<state_dir>/state.json` directly.

## Checks

- `claims_audited_against_truth`: every claim that can be wrong was checked against its source or the real code, and ended as verified, corrected, removed or not verifiable.
- `simulation_math_parity`: worked numbers and figures match an independent calculation in at least two states, one of them at the limit. Figures with states match the sequence derived from the reference.
- `analogies_and_limits_tagged`: every analogy is labelled as one and says where it stops being true.
- `repaired_and_revalidated`: what was wrong is corrected or removed, the verification block has its sources, counts and date, and the page passes its check with exit code `0`.

## Sources

Source: mxplain-skills (`https://github.com/acaprino/mxplain`, commit `e0d37223b9303ca9d05b7da38f5805b2f5e88586`, MIT).
- Selected paths: `skills/mxplain-verify/SKILL.md` (packaged as `SKILL.source.md`), and the scripts of `skills/mxplain`.
- Relations: follows every `html-explainer`, and works alone on a page that already exists.
