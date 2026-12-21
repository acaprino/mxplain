# MXplain router

Verified, technical-minimalist interactive HTML explainers across concepts, papers, processes, and real codebases. One row per capability; the host AI selects capability and intent pairs by meaning after `classification-required` returns `prompts/classify.md` and catalog metadata. Python validates task/stack/catalog binding, orders declared prerequisites, and manages step evidence without classifying user text.

| id | role | when | after | outputs | intents |
|---|---|---|---|---|---|
| codebase-explainer | code-intake | — | — | codebase_trace | mxplain.codebase-bugfix, mxplain.codebase-mechanism |
| html-explainer | explainer-author | — | — | explainer_html | mxplain.explain-concept, mxplain.explain-document, mxplain.explain-code |
| explainer-verify | quality-gate | — | — | verification_ledger | mxplain.verify-explainer |

## Harmonization record

- `mxplain-skills` (`acaprino/mxplain` release `v0.0.1`, commit `d0055c7ed6bab9fd22c14fc3382ab3d11d3573bc`, MIT): three companion skills absorbed as three on-demand capabilities (`codebase-explainer`, `html-explainer`, `explainer-verify`) with zero session-wide policy and zero hooks (`delivery.json`).
- 2026-12-01 portfolio decision: removed `text-humanizer` as an intake source (`text-humanize`, `mxplain-humanize`) so MXplain stops colliding with the standalone `text-humanizer` plugin; `html-explainer` Step 5 relies solely on `mxplain-skills`'s own native `references/prose-humanize.md`. Browser `html-deck` is permanently closed as removed. MXplain is the sole owner of HTML explainers across the `m*` portfolio.
- Ownership split: `codebase-explainer` owns grounded code tracing (`codebase_trace`), `html-explainer` owns single-file HTML assembly and structural validation (`explainer_html`), and `explainer-verify` owns claim-by-claim anti-hallucination auditing (`verification_ledger`). No duplicate output producers and no conflicts.
- Links: `html-explainer` conditionally `needs` `codebase-explainer` when the subject is source code or a bug fix (`reads: ["codebase_trace"]`), and `explainer-verify` reads `explainer_html` and `codebase_trace` both as the mandatory final gate after generation and standalone on existing HTML explainers.
- 2026-12-01 ADR-0041/0042 pass: added explicit minimal JSON output shapes across all 3 capabilities, explicit intent branches, expanded `eval-cases.json` to 12 cases, and added `trigger-eval-cases.json` (10 cases).
