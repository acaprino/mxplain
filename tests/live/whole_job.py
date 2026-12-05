"""Whole jobs: a request carried from the first message to the delivered work, with a simulated person answering.

Each job of `jobs.json` opens a real headless Claude Code session with this repository's plugin loaded and sends
the task. After every turn a second model, which holds only the persona and the conversation so far, writes
what that person would answer (it approves reasonable proposals and says DONE when the work is delivered). The
session is resumed with that answer until DONE or the turn limit. Nothing else steers it.

What is kept for each job, under --out: every turn's stream and events, the conversation, the coordinator's
state (the plan, the outputs and checks recorded, whether the map was completed) and the files the session wrote
in its project. `summary.json` gathers them: read it, and the delivered files, to judge the job.

    python tests/live/whole_job.py [--only id,id] [--model sonnet] [--user-model sonnet] [--out DIR] [--plugin-dir DIR]

It needs the `claude` command, signed in, and spends real tokens: a job runs for minutes and costs from under a
dollar to a few dollars. It is not collected by pytest.

A job: {"id", "task", "persona", "files"?: {path: text}, "setup"?: a file beside this one whose
prepare(run_dir, plugin_dir) returns {"plugin_dir", "env", "stop"} to run the job against stand-ins of outside
services, "max_user_turns"?, "max_turns"?, "timeout"?}.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from host_session import ADAPTER, HERE, SLUG, Trace, host_command, write_files

USER_RULES = (
    "You are playing a person who asked an AI assistant for help. Below are who you are, what you know, and the conversation so far.\n"
    "Write ONLY your next message to the assistant, in the language you opened with, as a busy person would: one to four sentences.\n"
    "- Answer what it asked, from what you know. If it offers options with a recommendation, take the recommendation.\n"
    "- If it asks for approval to continue, approve and tell it to carry on to the end without stopping for small things.\n"
    "- If it asks something you do not know, say so and tell it to use its best judgment.\n"
    "- Never do the assistant's work, never mention plugins, skills or tools.\n"
    "- If the assistant has delivered everything you asked for and is not waiting on you, answer exactly: DONE\n"
    "- If the assistant says it cannot continue for a reason you cannot fix, answer exactly: DONE\n")


def simulated_user(persona: str, transcript: list[dict], model: str, cwd: Path) -> str:
    talk = "\n\n".join(f"[{'YOU' if t['who'] == 'user' else 'ASSISTANT'}]\n{t['text'][-6000:]}" for t in transcript)
    prompt = f"{USER_RULES}\n# Who you are and what you know\n{persona}\n\n# Conversation so far\n{talk}\n\n# Your next message"
    done = subprocess.run(["claude", "-p", prompt, "--model", model, "--max-turns", "1", "--tools", ""], cwd=cwd,
                          capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
    return done.stdout.strip() or "DONE"


def turn(job: dict, run_dir: Path, project: Path, plugin_dir: Path, extra_env: dict, message: str, session: str | None,
         model: str | None, index: int):
    command = host_command(message, [plugin_dir], job.get("max_turns", 90), model, session)
    env = {**os.environ, "MURO_STATE_HOME": str(run_dir / "state"), "PYTHONDONTWRITEBYTECODE": "1", **extra_env}
    trace, session_id, started = Trace(SLUG, None), session, time.time()
    with open(run_dir / f"stream-{index}.jsonl", "w", encoding="utf-8") as log, \
            open(run_dir / f"stderr-{index}.txt", "w") as errors, \
            subprocess.Popen(command, cwd=project, env=env, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, stderr=errors,
                             text=True, start_new_session=True) as proc:
        deadline = started + job.get("timeout", 2400)
        for line in proc.stdout:
            log.write(line)
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            session_id = event.get("session_id") or session_id
            trace.feed(event)
            if time.time() > deadline:
                trace.stopped = "timeout"
                os.killpg(proc.pid, signal.SIGTERM)
                break
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
    return trace, session_id, round(time.time() - started, 1)


def state_of(run_dir: Path) -> dict | None:
    files = sorted((run_dir / "state").glob("projects/*/*/state.json"), key=lambda p: p.stat().st_mtime)
    return json.loads(files[-1].read_text(encoding="utf-8")) if files else None


def prepared(job: dict, run_dir: Path, plugin_dir: Path) -> dict:
    if "setup" not in job:
        return {"plugin_dir": plugin_dir, "env": {}, "stop": lambda: None}
    spec = importlib.util.spec_from_file_location("job_setup", HERE / job["setup"])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.prepare(run_dir, plugin_dir)


def run_job(job: dict, out: Path, model: str | None, user_model: str, plugin_dir: Path) -> dict:
    run_dir = out / job["id"]
    shutil.rmtree(run_dir, ignore_errors=True)
    project = run_dir / "project"
    write_files(project, job.get("files", {}))
    setup = prepared(job, run_dir, plugin_dir)
    transcript, turns, session, message, last_cost = [], [], None, job["task"], 0.0
    try:
        for index in range(job.get("max_user_turns", 8) + 1):
            transcript.append({"who": "user", "text": message})
            trace, session, seconds = turn(job, run_dir, project, setup["plugin_dir"], setup["env"], message, session, model, index)
            final = (trace.final or {}).get("text") or (trace.texts[-1] if trace.texts else "")
            last_cost = (trace.final or {}).get("total_cost_usd") or last_cost  # a resumed session reports its running total
            state = state_of(run_dir)
            turns.append({"turn": index, "user": message, "seconds": seconds, "stopped": trace.stopped, "skills": trace.skills,
                          "coordinator": [{k: c.get(k) for k in ("via", "action", "capability", "focus", "confirm", "decides",
                                                                 "result_mode", "result_error")}
                                          | {"head": (c.get("result_head") or "")[:260]} for c in trace.calls],
                          "tools": trace.tools, "denials": trace.denials, "assistant": final,
                          "map_status": state and state.get("map_status")})
            (run_dir / "turns.json").write_text(json.dumps(turns, ensure_ascii=False, indent=1), encoding="utf-8")
            (run_dir / f"events-{index}.json").write_text(json.dumps(trace.events, ensure_ascii=False, indent=1), encoding="utf-8")
            transcript.append({"who": "assistant", "text": final or "(no answer)"})
            if trace.stopped or not final:
                break
            message = simulated_user(job["persona"], transcript, user_model, run_dir)
            if message.strip().upper().startswith("DONE"):
                turns.append({"turn": index + 1, "user": "DONE"})
                break
    finally:
        setup["stop"]()
    state = state_of(run_dir)
    answered = [t for t in turns if "assistant" in t]
    calls = [c for t in answered for c in t["coordinator"]]
    summary = {
        "id": job["id"], "model": model or "default", "turns": len(answered), "cost_usd": round(last_cost, 2),
        "seconds": round(sum(t["seconds"] for t in answered)), "map_status": state and state.get("map_status"),
        "plan": state and state.get("plan"), "outputs_recorded": state and sorted(state.get("outputs", {})),
        "checks": state and [{k: r.get(k) for k in ("capability", "name", "status")} for r in state.get("results", [])],
        "skills": [s for t in answered for s in t["skills"]],
        "coordinator_calls": [f"{c['action']}{':' + c['capability'] if c.get('capability') else ''}->{c['result_mode']}"
                              f"{' REJECTED' if c['result_error'] else ''}" for c in calls],
        "rejected_calls": [c["head"] for c in calls if c["result_error"]],
        "tool_counts": {name: sum(t["tools"].count(name) for t in answered) for name in sorted({n for t in answered for n in t["tools"]})},
        "files": sorted(str(p.relative_to(project)) for p in project.rglob("*") if p.is_file() and ".git" not in p.parts),
        "ended": "the person said DONE" if "assistant" not in turns[-1] else "turn limit, timeout or no answer",
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    (run_dir / "transcript.json").write_text(json.dumps(transcript, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--jobs-file", default=str(HERE / "jobs.json"))
    parser.add_argument("--only", help="job ids, comma-separated")
    parser.add_argument("--model", help="the host's model; the host's default when omitted")
    parser.add_argument("--user-model", default="sonnet", help="the model that plays the person")
    parser.add_argument("--out", default=str(Path(tempfile.gettempdir()) / f"{SLUG}-jobs"))
    parser.add_argument("--plugin-dir", default=str(ADAPTER))
    args = parser.parse_args()
    if not shutil.which("claude"):
        print("The `claude` command is not on PATH: a live session needs Claude Code installed and signed in.")
        return 2
    jobs = json.loads(Path(args.jobs_file).read_text(encoding="utf-8"))["jobs"]
    if args.only:
        jobs = [job for job in jobs if job["id"] in set(args.only.split(","))]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for job in jobs:
        summary = run_job(job, out, args.model, args.user_model, Path(args.plugin_dir).resolve())
        print(json.dumps({k: summary[k] for k in ("id", "turns", "cost_usd", "seconds", "map_status", "plan",
                                                  "coordinator_calls", "ended")}, ensure_ascii=False), flush=True)
        print(f"  files and transcript in {out / job['id']}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
