---
name: mxplain-explain
description: Use when turning a concept, paper, article, PDF or technical process into a verified, interactive offline HTML page with operable visuals. Exclude short chat replies, standalone prose editing and audits of existing pages. Use the mxplain coordinator for an existing audit plus a separate new page. If a required renderer such as Visualize is known unavailable and the user has not authorized a substitute, ask before invoking. An approved native alternative can proceed.
user-invocable: false
allowed-tools: Bash(python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/mukade.py *) Bash(python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/mukade.py" *) PowerShell(python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/mukade.py *) PowerShell(python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/mukade.py" *) Read(${CLAUDE_PLUGIN_ROOT}/**) Read(/${CLAUDE_PLUGIN_ROOT}/**)
---

# MXplain

Work in the current checkout. Reuse its dependencies and valid build outputs, and run checks scoped to the task. If the user explicitly requests an isolated checkout, use a Git worktree. For that request, reuse the worktree already assigned to this task. If a new worktree is needed, use the host's native Git worktree tool when available, or run `git worktree add` if the host has no such tool. Use one directory in system temp only when a tool needs scratch files. When the task ends or fails, remove only the scratch files you created in that directory. The coordinator's state directory is reserved for its own metadata.


## Coordinated work

Start every request in the coordinated workflow. Read [Coordinated work](../mxplain/SKILL.md#coordinated-work) in the main skill. Include `mxplain-explain` and every other area the result needs in `--focus`. Use `${CLAUDE_PLUGIN_ROOT}/skills/mxplain/mukade.py` for its CLI commands. Invoke this skill again for covered follow-ups. Speak to the user about the work.

## Classification rules

The coordinated workflow uses [the package rules](../mxplain/prompts/classify.md).
