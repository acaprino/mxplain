"""Live sessions: what a real host does with this plugin, one request at a time.

Each scenario of `scenarios.json` is one request, sent to a real headless Claude Code session that has this
repository's plugin loaded (and nothing else of the user's). The session is stopped as soon as the host has
submitted its plan. Nothing is decided here: the host's model decides, this file records what it did and
compares it with what the scenario expects:

- the skills the host opened (the first jump),
- the coordinator calls it made, through the MCP tool or the launcher, and the answers it got,
- the decision the runtime accepted (status, capabilities, intents) and the calls it rejected first,
- zero-load (no skill opened), coordinator bypass (a skill opened, then the work done without a plan), and
  over-trigger (a skill opened for a request the plugin should leave alone).

    python tests/live/host_session.py [--only id,id] [--model sonnet] [--jobs 4] [--out DIR]
                                      [--plugin-dir DIR] [--also DIR ...] [--scenarios FILE]

It needs the `claude` command, signed in, and spends real tokens: a scenario costs a few cents. It is not
collected by pytest. `--plugin-dir` tests another build of the adapter (for example the one inside an unpacked
project file, `release/<slug>/adapters/claude-code`); `--also` loads other plugins beside it, to see whether
they take each other's requests. The exit status is 1 when a scenario fails.

A scenario: {"id", "task", "files"?: {path: text}, "max_turns"?, "timeout"?, "expect": {...}}, where expect holds
`skills_any` (one of these skills is opened), `must_include` / `must_exclude` (capabilities of the route),
`must_include_any` (groups, one capability of each), `capabilities_any` (whole routes, any one accepted, with
`status`), or `abstain` (no skill is opened; `no_match_ok` accepts a skill that then answers no match).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SLUG = next(REPO.glob("*.mp")).stem
ADAPTER = REPO / SLUG / "adapters" / "claude-code"
ALLOW = ["Skill", "Read", "Glob", "Grep", "Write", "Edit", "WebSearch", "WebFetch", "Bash", "Task", "Agent", "ToolSearch",
         "TodoWrite"]


def plugin_name(directory: Path) -> str:
    return json.loads((directory / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"]


def host_command(message: str, plugin_dirs: list[Path], max_turns: int, model: str | None, session: str | None = None):
    """The headless session: the plugins loaded from their folders, their own tools allowed, nothing else changed."""
    allow = list(ALLOW)
    command = ["claude", "-p", message]
    if session:
        command += ["--resume", session]
    for directory in plugin_dirs:
        name = plugin_name(directory)
        config = directory / ".mcp.json"
        servers = json.loads(config.read_text(encoding="utf-8")).get("mcpServers", {}) if config.is_file() else {}
        for server in (name, f"{name}-tools", f"{name}-coordinator"):
            if servers.get(server, {}).get("args", [])[-1:] in (["coordinator-server"], ["tools-server"]):
                allow.append(f"mcp__plugin_{name}_{server}")
        command += ["--plugin-dir", str(directory)]
    command += ["--output-format", "stream-json", "--verbose", "--max-turns", str(max_turns),
                "--settings", json.dumps({"permissions": {"allow": allow}})]
    return command + (["--model", model] if model else [])


def write_files(project: Path, files: dict[str, str]) -> None:
    project.mkdir(parents=True)
    for name, body in files.items():
        target = project / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(project)], check=False)


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(part.get("text", "") if isinstance(part, dict) else str(part) for part in content)
    return json.dumps(content, ensure_ascii=False)


def _first_json(text: str):
    decoder = json.JSONDecoder()
    start = text.find("{")
    while start != -1:
        try:
            return decoder.raw_decode(text, start)[0]
        except json.JSONDecodeError:
            start = text.find("{", start + 1)
    return None


def _coordinator_call(name: str, tool_input: dict, default_plugin: str):
    """A coordinator call, whichever transport the host used: the MCP tool or the launcher in a shell."""
    match = re.fullmatch(r"mcp__plugin_([a-z0-9-]+)_\1(?:-coordinator)?__coordinate", name)
    if match:
        payload = tool_input.get("payload")
        return {"via": "mcp", "plugin": match.group(1), "action": tool_input.get("action"), "focus": tool_input.get("focus"),
                "brief": tool_input.get("brief", False), "confirm": tool_input.get("confirm", False),
                "capability": tool_input.get("capability"), "payload": payload, "decides": payload is not None}
    command = str(tool_input.get("command", ""))
    launcher = re.search(r"muro\.py\"?'?\s+(plan|resume|record|check|complete|step|unlock)\b", command)
    if name in {"Bash", "PowerShell"} and launcher:
        owner = re.search(r"/([a-z0-9]+)/adapters/[a-z-]+/skills/", command)
        focus = re.search(r"--focus[= ]\"?([\w,#-]+)", command)
        payload = None
        for flag in ("--classification-json", "--step-json", "--outputs-json", "--result-json"):
            index = command.find(flag)
            if index != -1:
                payload = _first_json(command[index:])
        if "--classification" in command and not (isinstance(payload, dict) and "status" in payload):
            payload = None  # shell quoting broke the JSON apart: the runtime's own record decides
        return {"via": "shell", "plugin": owner.group(1) if owner else default_plugin, "action": launcher.group(1),
                "focus": focus.group(1).split(",") if focus else None, "brief": "--brief" in command,
                "confirm": "--confirm" in command, "capability": None, "payload": payload,
                "decides": "--classification" in command, "command": command[:400]}
    return None


class Trace:
    """What one session did, fed one stream event at a time (live, or again from a saved stream)."""

    def __init__(self, default_plugin: str, stop_after: str | None):
        self.default_plugin, self.stop_after = default_plugin, stop_after
        self.events, self.skills, self.calls, self.tools, self.texts, self.denials = [], [], [], [], [], []
        self.pending: dict[str, dict] = {}
        self.plan_result = None
        self.stopped = None
        self.final = None

    def feed(self, event: dict) -> None:
        kind = event.get("type")
        if kind == "assistant":
            for part in event["message"]["content"]:
                if part["type"] == "text" and part["text"].strip():
                    self.texts.append(part["text"])
                    self.events.append({"say": part["text"][:600]})
                elif part["type"] == "tool_use":
                    name, tool_input = part["name"], part["input"]
                    if name == "Skill":
                        self.skills.append(tool_input.get("skill"))
                        self.events.append({"skill": tool_input.get("skill"), "args": str(tool_input.get("args", ""))[:300]})
                        self.pending[part["id"]] = {"skill": tool_input.get("skill")}
                        continue
                    call = _coordinator_call(name, tool_input, self.default_plugin)
                    if call:
                        self.calls.append(call)
                        self.pending[part["id"]] = call
                        self.events.append({"coordinator": {k: v for k, v in call.items() if k in ("via", "plugin", "action", "focus", "brief", "confirm", "capability", "decides")}})
                    else:
                        self.tools.append(name)
                        self.pending[part["id"]] = {"tool": name}
                        self.events.append({"tool": name, "input": json.dumps(tool_input, ensure_ascii=False)[:300]})
        elif kind == "user" and isinstance(event["message"]["content"], list):
            for part in event["message"]["content"]:
                if part.get("type") != "tool_result":
                    continue
                origin = self.pending.pop(part.get("tool_use_id"), None)
                body = _text(part.get("content"))
                if origin is None:
                    continue
                if "action" in origin:
                    mode = re.search(r'"mode":\s*"([\w-]+)"', body)
                    origin["result_mode"] = mode.group(1) if mode else None
                    failed = bool(part.get("is_error")) or (mode is None and origin["action"] == "plan")
                    origin["result_error"] = failed
                    origin["result_chars"] = len(body)
                    origin["result_persisted"] = "Output too large" in body[:200] or "exceeds maximum allowed tokens" in body[:400]
                    origin["result_head"] = body[:900]
                    self.events.append({"coordinator_result": origin["result_mode"], "error": failed, "head": body[:300]})
                    if origin["action"] == "plan" and origin.get("decides") and not failed and self.plan_result is None:
                        capability = re.search(r'"capability":\s*"([\w-]+)"', body)
                        intent = re.search(r'"intent":\s*"([\w.-]+)"', body)
                        self.plan_result = {"mode": origin["result_mode"], "head": body[:900], "plugin": origin["plugin"],
                                            "payload": origin.get("payload"),
                                            "capability": capability.group(1) if capability else None,
                                            "intent": intent.group(1) if intent else None}
                        if self.stop_after == "plan":
                            self.stopped = "plan"
                elif "skill" in origin:
                    if part.get("is_error"):
                        self.events.append({"skill_error": body[:300]})
                elif part.get("is_error"):
                    self.events.append({"tool_error": origin.get("tool"), "head": body[:300]})
        elif kind == "system" and event.get("subtype") == "permission_denied":
            self.denials.append(event.get("tool_name"))
        elif kind == "result":
            self.final = {k: event.get(k) for k in ("subtype", "num_turns", "total_cost_usd", "terminal_reason")}
            self.final["text"] = event.get("result", "")


def summarize(trace: Trace, scenario: dict, plugin: str, model: str | None, run_dir: Path, seconds) -> dict:
    calls, plan_result = trace.calls, trace.plan_result
    decision, selections, status, plan_steps, routed_plugin = None, [], None, None, None
    for state_file in sorted((run_dir / "state").glob("projects/*/*/state.json")):
        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        decision = state.get("classification") or decision
        plan_steps, routed_plugin = state.get("plan"), state_file.parent.name
    if decision is None and plan_result and isinstance(plan_result.get("payload"), dict):
        decision = plan_result["payload"]
    if isinstance(decision, dict):
        status = decision.get("status")
        selections = [{"capability": s.get("capability"), "intent": s.get("intent")} for s in decision.get("selections", [])
                      if isinstance(s, dict)]
    elif plan_result:
        mode = plan_result["mode"]
        status = {"no-match": "no_match", "no_match": "no_match", "needs-clarification": "needs_clarification",
                  "needs_clarification": "needs_clarification"}.get(mode, "selected")
        if status == "selected" and plan_result.get("capability"):
            selections = [{"capability": plan_result["capability"], "intent": plan_result.get("intent")}]
    if plan_result:
        routed_plugin = routed_plugin or plan_result.get("plugin")
    events = trace.events
    plan_errors = [c.get("result_head", "")[:400] for c in calls if c.get("action") == "plan" and c.get("result_error")]
    first_skill_at = next((i for i, e in enumerate(events) if "skill" in e), None)
    pre_skill_tools = [e["tool"] for e in events[:first_skill_at] if "tool" in e] if first_skill_at is not None else list(trace.tools)
    texts = trace.texts
    return {
        "id": scenario["id"], "plugin": plugin, "task": scenario["task"], "model": model or "default",
        "skills": trace.skills, "first_focus": next((c.get("focus") for c in calls if c.get("action") == "plan"), None),
        "used_brief": any(c.get("brief") for c in calls if c.get("action") == "plan"),
        "transport": sorted({c["via"] for c in calls}), "plugins_called": sorted({c["plugin"] for c in calls}),
        "decision_status": status, "selections": selections,
        "plan_result_mode": plan_result.get("mode") if plan_result else None, "plan_steps": plan_steps,
        "routed_plugin": routed_plugin, "plan_call_count": sum(1 for c in calls if c.get("action") == "plan"),
        "catalog_chars": [c.get("result_chars") for c in calls if c.get("action") == "plan" and not c.get("decides")],
        "catalog_overflow": any(c.get("result_persisted") for c in calls if c.get("action") == "plan"),
        "plan_validation_errors": plan_errors, "coordinator_actions": [c.get("action") for c in calls],
        "other_tools": trace.tools, "tools_before_skill": pre_skill_tools, "permission_denials": trace.denials,
        "stopped": trace.stopped or "end", "final": trace.final, "seconds": seconds,
        "last_text": texts[-1][:1500] if texts else None, "expect": scenario.get("expect"),
    }


def run_scenario(scenario: dict, out: Path, model: str | None, plugin_dirs: list[Path]) -> dict:
    run_dir = out / scenario["id"]
    shutil.rmtree(run_dir, ignore_errors=True)
    project = run_dir / "project"
    write_files(project, scenario.get("files", {}))
    command = host_command(scenario["task"], plugin_dirs, scenario.get("max_turns", 12), model)
    env = {**os.environ, "MURO_STATE_HOME": str(run_dir / "state"), "PYTHONDONTWRITEBYTECODE": "1"}
    trace = Trace(SLUG, "plan")
    started = time.time()
    with open(run_dir / "stream.jsonl", "w", encoding="utf-8") as log, open(run_dir / "stderr.txt", "w") as errors, \
            subprocess.Popen(command, cwd=project, env=env, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, stderr=errors,
                             text=True, start_new_session=True) as proc:
        deadline = started + scenario.get("timeout", 900)
        for line in proc.stdout:
            log.write(line)
            if time.time() > deadline:
                trace.stopped = "timeout"
                break
            try:
                trace.feed(json.loads(line))
            except json.JSONDecodeError:
                continue
            if trace.stopped:
                break
        if trace.stopped:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
    summary = summarize(trace, scenario, SLUG, model, run_dir, round(time.time() - started, 1))
    (run_dir / "events.json").write_text(json.dumps(trace.events, ensure_ascii=False, indent=1), encoding="utf-8")
    (run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary


def verdict(summary: dict) -> tuple[str, list[str]]:
    """Compare what the host did with what the scenario's author expected. Any listed alternative passes."""
    expect = summary.get("expect")
    if not expect:
        return "observed", []
    notes = []
    skills = [s.split(":")[-1] for s in summary["skills"] if s]
    capabilities = [s["capability"] for s in summary["selections"]]
    if expect.get("abstain"):
        refused = summary["decision_status"] in ("no_match", "needs_clarification")
        if (skills or summary["coordinator_actions"]) and not (refused and expect.get("no_match_ok")):
            notes.append(f"over-trigger: invoked {skills or summary['coordinator_actions']} -> {summary['decision_status']} {capabilities}")
        elif skills:
            notes.append(f"invoked {skills} then answered {summary['decision_status']}")
        return ("pass" if not any(n.startswith("over") for n in notes) else "FAIL"), notes
    if not skills:
        notes.append("zero-load: no skill invoked")
    elif "skills_any" in expect and not set(skills) & set(expect["skills_any"]):
        notes.append(f"wrong skill: {skills} (expected one of {expect['skills_any']})")
    options = expect.get("capabilities_any")
    if options is not None:
        if expect.get("status", "selected") != (summary["decision_status"] or "none"):
            notes.append(f"status {summary['decision_status']} (expected {expect.get('status', 'selected')})")
        elif options and not any(capabilities == option for option in options):
            missing = [sorted(set(option) - set(capabilities)) for option in options]
            extra = [sorted(set(capabilities) - set(option)) for option in options]
            notes.append(f"route {capabilities}; nearest expected missing {min(missing, key=len)} extra {min(extra, key=len)}")
    if skills and summary["decision_status"] is None:
        notes.append("coordinator bypass: skill loaded, " + ("catalog read, " if summary["coordinator_actions"] else "no coordinator call, ")
                     + "no classification submitted")
    for group in expect.get("must_include_any", []):
        if not set(group) & set(capabilities):
            notes.append(f"route lacks any of {group}")
    for required in expect.get("must_include", []):
        if required not in capabilities:
            notes.append(f"route lacks {required}")
    for banned in expect.get("must_exclude", []):
        if banned in capabilities:
            notes.append(f"route wrongly includes {banned}")
    if summary["plan_validation_errors"]:
        notes.append(f"{len(summary['plan_validation_errors'])} rejected plan call(s) before acceptance")
    hard = [n for n in notes if not n.endswith("before acceptance")]
    if skills and "skills_any" in expect:
        first = skills[0]
        if first not in expect["skills_any"] and set(skills) & set(expect["skills_any"]):
            notes.append(f"first skill was {first}")
    return ("FAIL" if hard else "pass"), notes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--scenarios", default=str(HERE / "scenarios.json"))
    parser.add_argument("--only", help="scenario ids, comma-separated")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--model", help="the host's model (sonnet, opus, ...); the host's default when omitted")
    parser.add_argument("--out", default=str(Path(tempfile.gettempdir()) / f"{SLUG}-live"))
    parser.add_argument("--plugin-dir", default=str(ADAPTER))
    parser.add_argument("--also", nargs="*", default=[], help="other plugins' Claude Code adapters to load beside it")
    args = parser.parse_args()
    if not shutil.which("claude"):
        print("The `claude` command is not on PATH: a live session needs Claude Code installed and signed in.")
        return 2
    scenarios = json.loads(Path(args.scenarios).read_text(encoding="utf-8"))["scenarios"]
    if args.only:
        scenarios = [s for s in scenarios if s["id"] in set(args.only.split(","))]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    plugin_dirs = [Path(args.plugin_dir).resolve(), *[Path(extra).resolve() for extra in args.also]]
    results = []
    with cf.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {pool.submit(run_scenario, s, out, args.model, plugin_dirs): s for s in scenarios}
        for future in cf.as_completed(futures):
            scenario = futures[future]
            try:
                summary = future.result()
            except Exception as exc:  # a broken run is a finding, not a crash of the batch
                summary = {"id": scenario["id"], "error": repr(exc), "skills": [], "selections": [], "coordinator_actions": [],
                           "plan_validation_errors": [], "decision_status": None, "expect": scenario.get("expect")}
            state, notes = verdict(summary)
            summary["verdict"], summary["notes"] = state, notes
            results.append(summary)
            cost = (summary.get("final") or {}).get("total_cost_usd")
            print(f"[{state:8}] {summary['id']:34} skills={[s.split(':')[-1] for s in summary['skills'] if s]} "
                  f"route={[s['capability'] for s in summary['selections']]} {'; '.join(notes)}"
                  f" ({summary.get('seconds')}s{', $%.2f' % cost if cost else ''})", flush=True)
    order = {s["id"]: i for i, s in enumerate(scenarios)}
    results.sort(key=lambda r: order[r["id"]])
    (out / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    failed = [r["id"] for r in results if r["verdict"] == "FAIL"]
    print(f"{len(results) - len(failed)}/{len(results)} as expected; results in {out}" + (f"; failed: {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
