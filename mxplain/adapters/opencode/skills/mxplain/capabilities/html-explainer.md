---
id: html-explainer
role: explainer-author
when: —
after: []
reads: ["codebase_trace"]
needs: [{"capability":"codebase-explainer","label":"When explaining source code","when":"The request explains a bug fix, PR/diff, repository overview, module, or execution flow in real source code.","reason":"What a page says about code must come from the code itself, with file and line, before the page is written."}]
outputs: ["explainer_html"]
checks: ["facts_from_sources", "page_complete", "validator_passes"]
intents: [{"id":"mxplain.explain-concept","description":"Explain an abstract concept, algorithm, protocol, technical process or decision as one verified, offline interactive HTML page.","excludes":["Short plain-text chat summaries not asking for an explainer page","Standalone fact-checking of an already built HTML explainer"]},{"id":"mxplain.explain-document","description":"Explain a research paper, article, PDF, RFC or transcript as one verified, offline interactive HTML page, in the order that is easiest to follow.","excludes":["Translating or editing a document without building an interactive HTML explainer","Standalone fact-checking of an already built HTML explainer"]},{"id":"mxplain.explain-code","description":"Explain a bug fix, diff, code mechanism or codebase as one verified, offline interactive HTML page, from a trace of the real code.","excludes":["Explaining non-code concepts or papers","Standalone fact-checking of an existing HTML explainer"]}]
intent_checks: {"mxplain.explain-concept":["facts_from_sources","page_complete","validator_passes"],"mxplain.explain-document":["facts_from_sources","page_complete","validator_passes"],"mxplain.explain-code":["facts_from_sources","page_complete","validator_passes"]}
tools: [{"name":"file-read","purpose":"Read the sources, the packaged method and a recorded codebase trace","required":true},{"name":"file-write","purpose":"Write the page into the workspace","required":true},{"name":"shell-exec","purpose":"Build and check the page, and try a requested Visualize player offline","required":true}]
hooks: []
conflicts: []
resumable: true
---

# Interactive HTML explainer

Explain a concept, a document, a process or code as one offline HTML page, with a figure the reader can operate.

## Behavior

1. Open `<package_root>/scripts/mxplain-skills/skills/mxplain/SKILL.source.md` and follow its steps 1 to 3. Its references and scripts are in that same folder. The companion skills it links are packaged as `SKILL.source.md` too.
2. When `recorded_outputs` holds `codebase_trace`, that trace is the list of facts. Open the repository again only for what the trace does not say.
3. Stop after step 3. The claim check is the next step of this work, `explainer-verify`, one for each page. A new page that follows an audit of another page is a separate file with its own check, whatever the outcome of the first.
4. Add a Visualize scene only as the last section of the source describes. It needs Node.js, and its check needs Python Playwright with Chrome or Chromium. If the user requires Visualize and it cannot be had, ask before choosing another renderer. The packaged example, a Venturi atomizer, is built with `node "<package_root>/scripts/mxplain-skills/skills/mxplain/scripts/visualize_venturi.mjs" <Visualize checkout> <player.html>`, on Node.js 24 and the revision of Visualize named in that file.

## Output handoff

Return `explainer_html` as JSON `{"html_path": "...", "language": "...", "source_mode": "concept|document|process|code", "widgets": ["..."], "validator_exit": 0}` through the coordinator's `step` command. The coordinator checks the file again when it receives it. Never edit `<state_dir>/map.md` or `<state_dir>/state.json` directly.

## Checks

- `facts_from_sources`: every statement on the page comes from the list of facts, each with its origin, and is as certain there as in its source.
- `page_complete`: in the user's language, the page has its three layers, the context block, an operable figure that computes what it shows, a worked example, a comparison table and the verification block.
- `validator_passes`: `build_page.py` exits with code `0`, and each `WARN` left has a reason.

## Sources

Source: mxplain-skills (`https://github.com/acaprino/mxplain`, commit `d82f17940cd69a0ac620d7fbc6aee1e0c20450d7`, MIT).
- Selected paths: `skills/mxplain/SKILL.md` (packaged as `SKILL.source.md`), `references/writing.md`, `references/figures.md`, `references/page.md`, and in `scripts/` the page builder, its shell, the validator and the Visualize helpers.
- Runtime dependencies: Python 3. Optional: Chrome, Edge or Chromium to open the page while checking it, Node.js for the syntax of its scripts.
- Relations: needs `codebase-explainer` when the subject is code, and is always followed by `explainer-verify`.
