# MXplain on codex

Install this complete adapter directory as the host's native plugin/package, including its manifest and entrypoint. `skills/mxplain` holds the standalone runtime, catalog, license notices and offline `GUIDE.html`. Install the discovery entries `skills/mxplain-explain`, `skills/mxplain-codebase`, `skills/mxplain-verify`, `skills/mxplain-humanize` beside it, in the same skills folder: each holds only a SKILL.md that runs the runtime of `skills/mxplain`. Open `skills/mxplain/GUIDE.html` for this release's illustrated decision graph and commands. The universal fallback is `python muro.py` inside that folder. See README.md in the source project for current verification limits.

This package absorbs these skills or plugins: `mxplain-codebase`, `mxplain-verify`, `text-humanizer`, `humanize`. If any is installed on this host, switch it off: hosts pick a skill by its description, and an installed original competes with this coordinator for the same requests.

`policy.md`, the Muro system section, registers automatically through `SessionStart` and `SubagentStart` in `hooks/hooks.json`, adding developer instructions on startup, resume, clear, compaction, fork and subagent creation. Codex's own hook trust review and feature policy still apply. Install or load the complete adapter as a native plugin/package; copying only its skills does not load the policy. The factory never edits host configuration or changes permissions.

## Install

```sh
codex plugin marketplace add <path of this folder>
codex plugin add mxplain@mxplain
```

Then open `/hooks` in Codex, trust this plugin's hooks and start a new thread. Codex skips every plugin's hooks until its user reviews them, and asks again when a release changes them, so what this release declares is not active on Codex until that review. No package can skip it.
