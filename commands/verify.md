---
description: Run a claim-by-claim anti-hallucination audit on an existing HTML explainer against primary sources or code.
argument-hint: "<path to HTML explainer> [source path or URL]"
---

Use the `mxplain-verify` skill (`${CLAUDE_PLUGIN_ROOT}/skills/mxplain-verify/SKILL.md`) to fact-check `$ARGUMENTS`.

Follow the full verification gate:
1. Extract every checkable factual claim, numerical figure, formula, code reference, and interactive simulation rule.
2. Verify each claim against primary sources, real codebase files, or direct computation — never trust memory alone.
3. Enforce clean epistemic tagging: clearly separate `[Analogy]` from `[Verified]`, and fix or cut every unsupported or distorted claim.
4. Update the explainer's verification footer, re-run `python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/scripts/validate_explainer.py" <output-html>`, and output a concise verification ledger showing Verified, Fixed, Cut, and Unverifiable items.
