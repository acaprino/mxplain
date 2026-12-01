# MXplain router

Verified, technical-minimalist interactive HTML explainers across concepts, papers, processes, and real codebases. One row per capability; the host AI selects capability and intent pairs by meaning after `classification-required` returns `prompts/classify.md` and catalog metadata. Python validates task/stack/catalog binding, orders declared prerequisites, and manages step evidence without classifying user text.

| id | role | when | after | outputs | intents |
|---|---|---|---|---|---|
| codebase-explainer | code-intake | — | — | codebase_trace | mxplain.codebase-bugfix, mxplain.codebase-mechanism |
| html-explainer | explainer-author | — | — | explainer_html | mxplain.explain-concept, mxplain.explain-document, mxplain.explain-code |
| explainer-verify | quality-gate | — | — | verification_ledger | mxplain.verify-explainer |

## Harmonization record

- `mxplain-skills` (`acaprino/mxplain` release `v0.0.1`, commit `401d724c057fdadae19116edb59c10a658cad871`, MIT): three companion skills absorbed as three on-demand capabilities with zero session-wide policy and zero hooks (`delivery.json`).
- Ownership split: `codebase-explainer` owns grounded code tracing (`codebase_trace`), `html-explainer` owns single-file HTML assembly, prose humanization, and structural validation (`explainer_html`), and `explainer-verify` owns claim-by-claim anti-hallucination auditing and in-place repair (`verification_ledger`). No duplicate output producers and no conflicts.
- Links: `html-explainer` conditionally `needs` `codebase-explainer` when the subject is source code or a bug fix (`reads: ["codebase_trace"]`), and `explainer-verify` reads `explainer_html` and `codebase_trace` both as the mandatory final gate after generation and as a standalone auditor for existing HTML explainers.
- LLM review: checked concept explainers (`html-explainer` -> `explainer-verify`), bug-fix/codebase explainers (`codebase-explainer` -> `html-explainer` -> `explainer-verify`), standalone audits (`explainer-verify`), and out-of-scope requests (`no_match`).
