---
description: Explain any concept, paper, article, PDF, or process as a verified, technical-minimalist interactive HTML page.
argument-hint: "<topic, URL, or file path>"
---

Use the `mxplain` skill (`${CLAUDE_PLUGIN_ROOT}/skills/mxplain/SKILL.md`) to explain `$ARGUMENTS` as a self-contained, technical-minimalist interactive HTML explainer.

Follow the full `mxplain` workflow:
1. Detect the source mode (concept, paper/article/PDF, process/decision; or delegate to `mxplain-codebase` if `$ARGUMENTS` points to a repository or source code).
2. Gather and verify primary facts before writing prose.
3. Build the single-file interactive HTML page in the same language as the user's request, combining Feynman progressive depth, ADHD-friendly chunking, operable SVG/Canvas visuals, and X-vs-Y comparisons.
4. Run the mandatory `mxplain-verify` anti-hallucination gate (`${CLAUDE_PLUGIN_ROOT}/skills/mxplain-verify/SKILL.md`) claim by claim.
5. Run the natural prose pass (`${CLAUDE_PLUGIN_ROOT}/skills/mxplain/references/prose-humanize.md`) so prose sounds human and ADHD-scannable without altering verified facts.
6. Run `python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/scripts/validate_explainer.py" <output-html>` and fix every reported error before presenting the file path.
