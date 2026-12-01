# MXplain router

Verified, technical-minimalist interactive HTML explainers across concepts, papers, processes, and real codebases. One row per capability; the host AI selects capability and intent pairs by meaning after `classification-required` returns `prompts/classify.md` and catalog metadata. Python validates task/stack/catalog binding, orders declared prerequisites, and manages step evidence without classifying user text.

| id | role | when | after | outputs | intents |
|---|---|---|---|---|---|
| codebase-explainer | code-intake | — | — | codebase_trace | mxplain.codebase-bugfix, mxplain.codebase-mechanism |
| html-explainer | explainer-author | — | — | explainer_html | mxplain.explain-concept, mxplain.explain-document, mxplain.explain-code |
| explainer-verify | quality-gate | — | — | verification_ledger | mxplain.verify-explainer |
| text-humanize | prose-humanization | — | — | humanize_report | writing.humanize-prose |

## Harmonization record

- `mxplain-skills` (`acaprino/mxplain` release `v0.0.1`, commit `d0055c7ed6bab9fd22c14fc3382ab3d11d3573bc`, MIT): three companion skills absorbed as three on-demand capabilities with zero session-wide policy and zero hooks (`delivery.json`).
- `text-humanizer` (`acaprino/text-humanizer` static commit `c4d8276cd0c7dea91a60c9ba49431785d07aea1c`, upstream plugin `2.0.0`, MIT): absorbed on 2026-12-01 as one on-demand capability (`text-humanize`, `resumable: true`) with entry `mxplain-humanize` (absorbing `text-humanizer` and `humanize`), zero session-wide policy and zero hooks (`delivery.json`).
- Ownership split: `codebase-explainer` owns grounded code tracing (`codebase_trace`), `html-explainer` owns single-file HTML assembly and structural validation (`explainer_html`), `explainer-verify` owns claim-by-claim anti-hallucination auditing (`verification_ledger`), and `text-humanize` owns standalone prose/file humanization without invented facts (`humanize_report`). No duplicate output producers and no conflicts.
- Links: `html-explainer` conditionally `needs` `codebase-explainer` when the subject is source code or a bug fix (`reads: ["codebase_trace"]`), `explainer-verify` reads `explainer_html` and `codebase_trace` both as the mandatory final gate after generation and standalone on existing HTML explainers, and `html-explainer` Step 5 links to `<package_root>/scripts/text-humanizer/` (references and optional read-only editor agent) as working material for its `prose-humanize.md` natural-prose pass (`text-humanizer` works in synergy with `mxplain-skills`, not alone).
- LLM review: checked concept explainers (`html-explainer` -> `explainer-verify`), bug-fix/codebase explainers (`codebase-explainer` -> `html-explainer` -> `explainer-verify`), standalone audits (`explainer-verify`), standalone prose/file humanization (`text-humanize`), and out-of-scope requests (`no_match`).
