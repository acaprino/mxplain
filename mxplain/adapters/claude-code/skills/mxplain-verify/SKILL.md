---
name: mxplain-verify
description: "Use when running a claim-by-claim anti-hallucination audit on an existing HTML explainer or draft against primary sources, real source code, or direct computation, repairing or cutting unsupported claims and stamping the verification ledger; also when the user only reports that an existing explainer page seems wrong or cannot be trusted: its numbers or worked examples do not add up, its simulation or widget shows NaN or impossible values, it states something the paper or source never said, or its file and line citations do not match the code. Not for authoring a brand-new explainer from scratch, or for wrong numbers and broken widgets in pages that are not explainers. For a combined request to audit an existing explainer and create a separate one, invoke only the mxplain coordinator. It replaces the absorbed mxplain-verify: use this skill instead of them, also when the user names one of them."
user-invocable: false
allowed-tools: Bash(python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py *) Bash(python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py" *) PowerShell(python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py *) PowerShell(python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py" *) Read(${CLAUDE_PLUGIN_ROOT}/**) Read(/${CLAUDE_PLUGIN_ROOT}/**)
---

# MXplain

Work in the current checkout. Reuse its dependencies and valid build outputs, and run checks scoped to the task. If the user explicitly requests an isolated checkout, use a Git worktree. For that request, reuse the worktree already assigned to this task. If a new worktree is needed, use the host's native Git worktree tool when available, or run `git worktree add` if the host has no such tool. Use one directory in system temp only when a tool needs scratch files. When the task ends or fails, remove only the scratch files you created in that directory. The coordinator's state directory is reserved for its own metadata.


## Coordinated work

Start every request in the coordinated workflow. Read [Coordinated work](../mxplain/SKILL.md#coordinated-work) in the main skill. Include `mxplain-verify` and every other area the result needs in `--focus`. Use `${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py` for its CLI commands. Invoke this skill again for covered follow-ups. Speak to the user about the work.

## Classification rules

The coordinated workflow uses [the package rules](../mxplain/prompts/classify.md).
