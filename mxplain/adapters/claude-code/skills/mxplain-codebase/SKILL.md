---
name: mxplain-codebase
description: "Use when explaining a bug fix, PR/diff, repository overview, module, or execution flow in real source code as a verified interactive HTML explainer grounded in exact file:line citations, verbatim micro-snippets, Architecture Delta diagrams, and execution steppers. Not for non-code concepts or standalone verification of an existing HTML file. It replaces the absorbed mxplain-codebase: use this skill instead of them, also when the user names one of them."
user-invocable: false
allowed-tools: Bash(python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py *) Bash(python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py" *) PowerShell(python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py *) PowerShell(python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py" *) Read(${CLAUDE_PLUGIN_ROOT}/**) Read(/${CLAUDE_PLUGIN_ROOT}/**)
---

# MXplain

Work in the current checkout. Reuse its dependencies and valid build outputs, and run checks scoped to the task. If the user explicitly requests an isolated checkout, use a Git worktree. Use one directory in system temp only when a tool needs scratch files. Remove the files you created when the task ends or fails. The coordinator's state directory is reserved for its own metadata.

For one authorized, independent operation, choose the matching procedure.
If the whole result needs more than one procedure, use Coordinated work before starting any part.
Use it also for a proposal, a continuation of mapped work or a request to resume later.

- [Codebase Explainer Intake](../mxplain/capabilities/codebase-explainer.md) (save outputs for other capabilities)
- [Explainer Anti-Hallucination Verification Gate](../mxplain/capabilities/explainer-verify.md) (load saved inputs first)

Use Coordinated work for Interactive HTML Explainer.

1. For a link marked **load saved inputs first**, call `coordinate` on `mxplain-coordinator`
   with action `inputs`, absolute project and capability ID (the filename without .md) before opening it.
   CLI: `python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py" inputs --project "<project>" --capability <id>`. Also use this check before
   changing files, sending data or saving a handoff, or if you need `<state_dir>`. For an active map,
   continue under Coordinated work.
2. Open the linked file relative to this skill. Match the intent and exclusions, follow its packaged originals,
   verify tools and hook permissions, and run the applicable intent checks. Use the launcher's folder as
   `<package_root>`. Announce a missing dependency's source and destination, install it as directed and verify it. A declined or failed installation blocks only the work that needs it.
   Keep the procedure's chosen engine.
3. Before answering, deliver the declared outputs. If the file prescribes a record, the link says to save
   outputs, or the user asked to save them, submit every output using `coordinate` (action `record`,
   `direct=true`, project, capability, outputs as payload). Each output value is a nonempty string:
   serialize a structured value to a JSON string. CLI: use one line,
   `python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py" record --project "<project>" --direct --capability <id> --outputs-json '<json>'`.
   A check you could not run belongs in the evidence. Report a failed handoff.

## Coordinated work

For dependencies, multiple operations, resumable work, an active map, or an uncertain match, use the coordinated workflow before starting. Read [Coordinated work](../mxplain/SKILL.md#coordinated-work) in the main skill. Include `mxplain-codebase` and every other area the result needs in `--focus`. Use `${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py` for its CLI commands. Invoke this skill again for covered follow-ups. Speak to the user about the work.

## Classification rules

The coordinated workflow uses [the package rules](../mxplain/prompts/classify.md).
