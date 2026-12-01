# MXplain on vscode-copilot

Install this complete adapter directory as the host's native plugin/package, including its manifest and entrypoint. `skills/mxplain` holds the standalone runtime, catalog, license notices and offline `GUIDE.html`. Install the discovery entries `skills/mxplain-explain`, `skills/mxplain-codebase`, `skills/mxplain-verify`, `skills/mxplain-humanize` beside it, in the same skills folder: each holds only a SKILL.md that runs the runtime of `skills/mxplain`. Open `skills/mxplain/GUIDE.html` for this release's illustrated decision graph and commands. The universal fallback is `python muro.py` inside that folder. See README.md in the source project for current verification limits.

This package absorbs these skills or plugins: `mxplain-codebase`, `mxplain-verify`, `text-humanizer`, `humanize`. If any is installed on this host, switch it off: hosts pick a skill by its description, and an installed original competes with this coordinator for the same requests.

`policy.md`, the Muro system section, registers automatically through `instructions/<slug>.instructions.md` (`applyTo: "**"`), copied into VS Code's user `prompts/` folder or the workspace's `.github/instructions/` folder. Install or load the complete adapter as a native plugin/package; copying only its skills does not load the policy. The factory never edits host configuration or changes permissions.

## Install

Copy the skill folders from `<path of this folder>/skills/` into `~/.copilot/skills/` (user-wide) or `.github/skills/` (workspace). Copy `instructions/*.instructions.md` into VS Code's user `prompts/` folder (`%APPDATA%/Code/User/prompts` on Windows, `~/Library/Application Support/Code/User/prompts` on macOS, `~/.config/Code/User/prompts` on Linux) or `.github/instructions/`. If `mcp.json` is present, merge its `servers` entries into VS Code's user `mcp.json` (replacing `<path of this folder>` with the adapter path). Everything this release declares is active from the next Copilot Chat session.
