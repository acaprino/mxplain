"""Generated native Hermes registration. No work runs until the host loads it."""
from pathlib import Path


def register(ctx):
    root = Path(__file__).resolve().parent
    for skill in sorted((root / "skills").glob("*/SKILL.md")):
        ctx.register_skill(skill.parent.name, skill)

    register_section = getattr(ctx, "register_system_prompt_section", None)
    if not callable(register_section):
        import warnings
        warnings.warn(
            'MXplain always-on policy is not active: upgrade Hermes to a version with register_system_prompt_section, then reload the plugin and start a new session. The packaged skills remain available.',
            RuntimeWarning, stacklevel=2,
        )
    else:
        # The build already bounded the policy (one allowance per contributing source); never cut it here.
        policy = (root / "policy.md").read_text(encoding="utf-8")
        if len(policy) <= 4000:
            register_section('mxplain.always-on', policy, position="after_memory", max_chars=4000)
        else:

            pieces = []
            for paragraph in policy.strip().split("\n\n"):
                if pieces and len(pieces[-1]) + 2 + len(paragraph) <= 8000:
                    pieces[-1] += "\n\n" + paragraph
                else:
                    pieces.append(paragraph)

            def sent(piece, history):
                for message in history or ():
                    if not isinstance(message, dict):
                        continue
                    for value in (message.get("api_content"), message.get("content")):
                        parts = value if isinstance(value, list) else [value]
                        for part in parts:
                            text = part.get("text") if isinstance(part, dict) else part
                            if isinstance(text, str) and piece in text:
                                return True
                return False

            def deliver(piece):
                # Once per session, and again when compression dropped it; never the same text twice.
                def policy_context(conversation_history=None, **_):
                    return None if sent(piece, conversation_history) else {"context": piece}
                return policy_context

            for piece in pieces:
                ctx.register_hook("pre_llm_call", deliver(piece))

    reminder = (root / "reminder.md").read_text(encoding="utf-8").strip()
    _slug = 'mxplain'
    _plugin_name = 'MXplain'

    def active_anchor():
        import json as _json
        import re as _re
        try:
            skill = root / "skills" / 'mxplain'
            bundle = skill / 'mukade-runtime.zip'
            if bundle.is_file():
                from importlib.util import module_from_spec
                from zipimport import zipimporter
                loader = zipimporter(str(bundle / "mukade"))
                # Hermes may still be running when Sync replaces the archive at this path.
                loader.invalidate_caches()
                spec = loader.find_spec("state_location")
                if spec is None:
                    return ""
                location = module_from_spec(spec)
                loader.exec_module(location)
                state_directory = location.state_directory
            else:
                import runpy
                runtime_dir = "mukade" if (skill / "mukade").is_dir() else "muro"
                location = runpy.run_path(str(skill / runtime_dir / "state_location.py"))
                state_directory = location["state_directory"]
            state_dir = state_directory(Path.cwd(), _slug)
            state = _json.loads((state_dir / "state.json").read_text(encoding="utf-8"))
        except (OSError, ValueError, ImportError):
            return ""
        if not isinstance(state, dict) or state.get("schema_version") != 2 or state.get("map_status") != "active":
            return ""
        map_id, plan = state.get("map_id"), state.get("plan")
        if not isinstance(map_id, str) or not _re.fullmatch(r"[0-9a-f]{32}", map_id):
            return ""
        if (not isinstance(plan, list) or not (1 <= len(plan) <= 25)
                or any(not isinstance(s, str) or not _re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*(?:#[1-9][0-9]*)?", s) for s in plan)):
            return ""
        outputs = state.get("outputs", {})
        if not isinstance(outputs, dict):
            return ""
        steps = ", ".join(plan)
        return (f"Active {_plugin_name} map {map_id}: plan {steps} "
                f"({len(outputs)} outputs recorded). Run resume or amend before changing plan.")

    def _recent_has(needle, history, tail):
        if not history:
            return False
        for message in list(history)[-tail:]:
            if not isinstance(message, dict):
                continue
            for value in (message.get("api_content"), message.get("content")):
                parts = value if isinstance(value, list) else [value]
                for part in parts:
                    text = part.get("text") if isinstance(part, dict) else part
                    if isinstance(text, str) and needle in text:
                        return True
        return False

    def turn_reminder_hook(conversation_history=None, **_):
        anchor = active_anchor()
        if anchor:
            if _recent_has(anchor, conversation_history, 4):
                return None
            return {"context": f"{reminder}\n{anchor}"}
        if not conversation_history or _recent_has(reminder, conversation_history, 6):
            return None
        return {"context": reminder}

    register_hook = getattr(ctx, "register_hook", None)
    if callable(register_hook):
        register_hook("pre_llm_call", turn_reminder_hook)
