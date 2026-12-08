---
name: mxplain-codebase
description: "Use when explaining a bug fix, PR/diff, repository overview, module, or execution flow in real source code as a verified interactive HTML explainer grounded in exact file:line citations, verbatim micro-snippets, Architecture Delta diagrams, and execution steppers. Not for non-code concepts or standalone verification of an existing HTML file. It replaces the absorbed mxplain-codebase: use this skill instead of them, also when the user names one of them."
user-invocable: false
allowed-tools: Bash(python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py *) Bash(python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py" *) PowerShell(python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py *) PowerShell(python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py" *) Read(${CLAUDE_PLUGIN_ROOT}/**) Read(/${CLAUDE_PLUGIN_ROOT}/**)
---

# MXplain

Work in the current checkout. Reuse its dependencies and valid build outputs, and run checks scoped to the task. If the user explicitly requests an isolated checkout, use a Git worktree. For that request, reuse the worktree already assigned to this task. If a new worktree is needed, use the host's native Git worktree tool when available, or run `git worktree add` if the host has no such tool. Use one directory in system temp only when a tool needs scratch files. When the task ends or fails, remove only the scratch files you created in that directory. The coordinator's state directory is reserved for its own metadata.


## Coordinated work

Start every request in the coordinated workflow. Read [Coordinated work](../mxplain/SKILL.md#coordinated-work) in the main skill. Include `mxplain-codebase` and every other area the result needs in `--focus`. Use `${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py` for its CLI commands. Invoke this skill again for covered follow-ups. Speak to the user about the work.

## Classification rules

The coordinated workflow uses [the package rules](../mxplain/prompts/classify.md).
