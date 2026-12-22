# MXplain router

Interactive HTML pages that explain a concept, a document, a process or code, with every claim checked. One row per capability. The host chooses capability and intent by meaning after `classification-required` returns `prompts/classify.md` and the catalog. The coordinator checks the decision, orders the prerequisites and keeps the evidence of each step.

| id | role | when | after | outputs | intents |
|---|---|---|---|---|---|
| codebase-explainer | code-intake | — | — | codebase_trace | mxplain.codebase-bugfix, mxplain.codebase-mechanism |
| html-explainer | explainer-author | — | — | explainer_html | mxplain.explain-concept, mxplain.explain-document, mxplain.explain-code |
| explainer-verify | quality-gate | — | — | verification_ledger | mxplain.verify-explainer |

## How the parts fit

- The method is this repository's own `skills/`, pinned at commit `879a959e022dd7a7e0bbb58c9aa7c0abf9cd78a2`. Each capability opens the skill it belongs to and adds only what the coordinated work needs: what to hand over and which checks to record.
- `codebase-explainer` collects the facts from code. `html-explainer` needs it only when the subject is code, and otherwise collects the facts itself.
- `explainer-verify` follows every `html-explainer`, one check for each page, and also works alone on a page that already exists.
- The scripts travel once, with the source. The coordinator runs the same validator the page builder runs.
- Editing prose that is not part of an explainer belongs to the separate `text-humanizer` plugin.
