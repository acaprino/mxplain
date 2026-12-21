---
name: mxplain-verify
description: "Use when auditing an existing HTML explainer or draft against primary sources, code and calculations. Check unsupported claims, citation mismatches, wrong examples, NaN and impossible simulation states. Exclude problems in dashboards or ordinary web pages. Use the mxplain coordinator for an audit plus a separate new page. It replaces the absorbed mxplain-verify: use this skill instead of them, also when the user names one of them."
user-invocable: false
allowed-tools: Bash(python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/mukade.py *) Bash(python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/mukade.py" *) PowerShell(python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/mukade.py *) PowerShell(python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/mukade.py" *) Read(${CLAUDE_PLUGIN_ROOT}/**) Read(/${CLAUDE_PLUGIN_ROOT}/**)
---

# MXplain

Work in the current checkout. Reuse its dependencies and valid build outputs, and run checks scoped to the task. If the user explicitly requests an isolated checkout, use a Git worktree. For that request, reuse the worktree already assigned to this task. If a new worktree is needed, use the host's native Git worktree tool when available, or run `git worktree add` if the host has no such tool. Use one directory in system temp only when a tool needs scratch files. When the task ends or fails, remove only the scratch files you created in that directory. The coordinator's state directory is reserved for its own metadata.


## Coordinated work

Start every request in the coordinated workflow. Read [Coordinated work](../mxplain/SKILL.md#coordinated-work) in the main skill. Include `mxplain-verify` and every other area the result needs in `--focus`. Use `${CLAUDE_PLUGIN_ROOT}/skills/mxplain/mukade.py` for its CLI commands. Invoke this skill again for covered follow-ups. Speak to the user about the work.

## Classification rules

The coordinated workflow uses [the package rules](../mxplain/prompts/classify.md).
