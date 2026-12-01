---
description: Explain a codebase overview or trace a single mechanism in source code as a verified interactive HTML page.
argument-hint: "<repo path, module, or mechanism>"
---

Use the `mxplain-codebase` skill (`${CLAUDE_PLUGIN_ROOT}/skills/mxplain-codebase/SKILL.md`) to explain `$ARGUMENTS`.

Follow the full grounded codebase workflow:
1. Inspect the real repository structure and trace actual execution paths with verified `file:line` references.
2. Separate high-level architecture from the single core mechanism so the reader never drowns in file listings.
3. Produce the self-contained technical-minimalist HTML explainer using `${CLAUDE_PLUGIN_ROOT}/skills/mxplain/`'s template and design system, in the user's language.
4. Run `mxplain-verify` (`${CLAUDE_PLUGIN_ROOT}/skills/mxplain-verify/SKILL.md`) against the real source files to verify every symbol, line range, and state transition.
5. Run the natural prose pass (`${CLAUDE_PLUGIN_ROOT}/skills/mxplain/references/prose-humanize.md`) on visible prose without touching code snippets, paths, or caveats.
6. Run `python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/scripts/validate_explainer.py" <output-html>` and fix every error before delivery.
