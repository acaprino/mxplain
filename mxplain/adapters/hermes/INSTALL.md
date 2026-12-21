# MXplain on hermes

Install this complete adapter directory as the host's native plugin/package, including its manifest and entrypoint. `skills/mxplain` holds the standalone runtime, catalog, license notices and offline `GUIDE.html`. Install the discovery entries `skills/mxplain-explain`, `skills/mxplain-codebase`, `skills/mxplain-verify` beside it, in the same skills folder: each holds only a SKILL.md that runs the runtime of `skills/mxplain`. Open `skills/mxplain/GUIDE.html` for this release's illustrated decision graph and commands. The universal fallback is `python mukade.py` inside that folder. See README.md in the source project for current verification limits.

This package absorbs these skills or plugins: `mxplain-codebase`, `mxplain-verify`. If any is installed on this host, switch it off: hosts pick a skill by its description, and an installed original competes with MXplain for the same requests. Install the hermes-mcp companion for the `mxplain` server, or use the skill launcher.

`policy.md`, the Mukade system section, registers automatically through `register_system_prompt_section`, preserving the host's core prompt. Requires a Hermes version exposing that API; an older host reports an explicit warning instead of claiming activation. After updating a policy, start a new session: a resumed session may retain its persisted system prompt. Not run in a live Hermes conversation. Install or load the complete adapter as a native plugin/package; copying only its skills does not load the policy. The factory never edits host configuration or changes permissions.

## Install

Run `mukade factory install "<path of this folder>" --harness hermes --home "<Hermes home>"`. Mukade prepares a local Git source and enables the plugin through Hermes.
