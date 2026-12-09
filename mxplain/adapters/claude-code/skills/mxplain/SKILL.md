---
name: mxplain
description: Use when work spans multiple MXplain areas (explaining any concept, bug fix, code change, codebase mechanism, research paper, article, PDF, or technical process as a verified, self-contained technical-minimalist interactive HTML page, or auditing an existing HTML explainer claim by claim, including when the user only reports that an explainer page looks wrong; numbers that do not add up, a simulation showing NaN or impossible values, a statement its source never made, or code citations that do not match the code. A request that combines auditing an existing explainer with creating a separate explainer uses this single coordinator entry, including when creation is conditional) or fits no single mxplain-* skill. MXplain multi-area coordinator; for one area invoke that mxplain-* skill instead. Never invoke a skill it absorbs; its entries name them.
allowed-tools: Bash(python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py *) Bash(python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py" *) PowerShell(python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py *) PowerShell(python "${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py" *) Read(${CLAUDE_PLUGIN_ROOT}/**) Read(/${CLAUDE_PLUGIN_ROOT}/**)
---

# MXplain

Work in the current checkout. Reuse its dependencies and valid build outputs, and run checks scoped to the task. If the user explicitly requests an isolated checkout, use a Git worktree. For that request, reuse the worktree already assigned to this task. If a new worktree is needed, use the host's native Git worktree tool when available, or run `git worktree add` if the host has no such tool. Use one directory in system temp only when a tool needs scratch files. When the task ends or fails, remove only the scratch files you created in that directory. The coordinator's state directory is reserved for its own metadata.


## Coordinated work

For dependencies, multiple operations, resumable work, an active map, or an uncertain match, use the coordinated workflow before starting.
`GUIDE.html` in the `mxplain` skill folder documents the available work.

This skill holds for the rest of the conversation. For a later request or a part of a larger task you are doing,
invoke this skill again before using it. The invocation is what lets the host run its launcher calls.
Speak to the user about the work. Run routing and record calls without announcing or recapping them.

This file holds no method. What MXplain knows about coordinated work (the procedure, the criteria and the checks of what it
absorbs) comes back from the coordinator, with the step. Until you have a step's instructions the work is done
by hand, however small the task and however short the file: size is no reason to skip the calls. A task for one
capability takes two calls to reach its instructions (the catalog, then your decision), with no map and no
approval, and one to hand its result over.

Use the `coordinate` tool of the `mxplain-coordinator` server for the actions below. Its
arguments, with `project` the absolute project directory in every call:

- read the catalog: `{"action": "plan", "project": "<project>", "task": "<user task>", "focus": ["<mxplain- skill>", "<another mxplain- skill>"]}`
- decide: `{"action": "plan", "project": "<project>", "task": "<same task>", "payload": {<decision>}}`,
  with `"confirm": true` when the user asked for the work to be done
- hand a step over: `{"action": "step", "project": "<project>", "map_id": "<map_id>", "capability": "<step_id>",
  "payload": {"outputs": {"<name>": "<text>"}, "checks": [{"name": "<check>", "status": "pass", "evidence": "<what was run or observed>"}]}}`
- hand over the result of a `direct` answer: `{"action": "record", "project": "<project>", "direct": true,
  "capability": "<capability>", "payload": {"<name>": "<text>"}}`
- `resume` takes nothing more; `complete` takes `map_id`; `check` takes `map_id`, `capability` and the check
  objects as `payload`. The options of the launcher examples have the same names: `new`, `amend`, `brief`
  and `verify_files` are true or false, `stack` and `preserve_completed` are arrays like `focus`.

`payload` is the JSON object itself, never its text, and every output value is text. An answer
carries the arguments of the call that follows it (`submit_arguments`, and at the end
`submit_check_arguments` and `submit_complete_arguments`): send them with your values in place of the `<…>`
marks. If the server is unavailable, use the Python commands below. Pass JSON inline or via stdin. When a
file is needed for shell escaping, use a unique temporary file outside the project and remove it even on failure.

1. Read the user's task and relevant project context. Decide which areas of MXplain the
   result needs: the skills named `mxplain-…` in your skill list (without a plugin prefix the
   host adds). Name every one of them in `--focus`, where a
   skill's name stands for all its capabilities, and run:
   `python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py plan --compact --focus <mxplain- skill>[,<another mxplain- skill>…] --task "<user task>" --project "<current project>"`.
   When none of them fits, run it with `--brief` in place of `--focus …`.
2. For `classification-required`, open the returned absolute `classification_rules` path
   (older runtimes use `prompts/classify.md` beside the launcher). Reuse
   those rules when already in context. Entries marked `brief` are part of the same catalog.
   If a brief entry is relevant, include it in `--focus <ids>` alongside the areas already in focus.
   A capability in focus through a skill's name lists its tools by name; what it uses each for comes with
   its step, and before that when `--focus` names the capability itself. `needs_to_judge`, when present,
   names the capabilities whose selection carries a `needs` judgment for each prerequisite listed, also
   for one that does not apply.
   The plan covers the whole request. Interpret it by meaning. Check tools, hook permissions and prerequisites.
   Submit the decision as the plan payload, with the returned task, stack_tokens and catalog_digest.
   Reuse applicable stack options such as `--stack stack:css-only`.
   `python ${CLAUDE_PLUGIN_ROOT}/skills/mxplain/muro.py plan --task "<same task>" --project "<current project>" --classification-json <decision-json>`.
   For a `selected` decision with the work authorized, add `--confirm` to that same call.
   For `no_match` or `needs_clarification`, stop and explain the result or ask its questions.
3. Follow the active capability and run its applicable checks. Use the returned `package_root`,
   `state_dir` and `recorded_outputs`. Open the relevant sections of named packaged originals
   as needed. Reuse the brief and approvals already in the conversation.
   If `direct`, record its `required_outputs` with `direct=true` before answering.
   CLI uses `record --direct --capability <capability> --outputs-json <json>` in the same project.
   When the step needs a runtime dependency that is missing (a package, a
   command-line tool, an application), install it as the instructions say: state
   in one line what is installed, from where and to where, then check it answers
   and continue. Do not stop to ask whether to install and do not switch to
   another engine; a failed install blocks only the work that depends on it.

## Classification rules

Read `prompts/classify.md` beside the launcher for the decision. For an active map,
use the commands below to continue or refine the work.

## For coordinated or resumable work

- If `confirm` (the call had no `--confirm`), repeat with `--confirm`. Show the ordered deliverables
  and get approval first unless the result says `approval: not-needed`. Use `resume` for the same work.
- If the user wants a fresh task saved for later and there is no active map, use `--new` with its
  confirmed selection even for one step. If `active_map` is true, resume or amend the existing work;
  start a replacement only when requested.
- For a change to an active request, classify again with `--amend`. To replace an active map
  with separate work or start again after a catalog change, use `--new`.
  Preserve completed steps only when their outputs and upstream inputs still apply. Inspect the
  previous evidence before passing `--preserve-completed`. Repeat the work when validity is uncertain.
- A step can run in an isolated agent when no user input is needed. Keep user decisions in the main session.
  Pi runs all steps there. Follow `submit` for each step before starting any of its `remaining_steps`.
  Send `{"outputs": {...}, "checks": [...]}` for the bound step and its listed checks.
- Use `submit_check` for remaining checks by their `checks_by_capability` owner, then `submit_complete`.
  Record `name`, `status` and evidence. Use `pass` or `fail` from actual checks, `not-tested`
  with a reason when a check could not run, or `not-applicable` when its declared condition does not hold.
  Leave the saved map and source plugins intact. On a stale map or wrong step, report the error.
