#!/usr/bin/env python3
"""Zero-dependency validator for multi-platform MXplain plugin packaging."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import unquote

KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?$")
BLOCK_SCALAR_RE = re.compile(r"^[>|][+-]?\d*$")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}|\bTODO:|\bTBD\b")
MANIFEST_PATHS = (
    Path("plugin.json"),
    Path(".claude-plugin/plugin.json"),
    Path("gemini-extension.json"),
)


def _strip_inline_comment(val: str) -> str:
    """Strip unquoted inline YAML comments (# preceded by whitespace)."""
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    idx = val.find(" #")
    if idx != -1:
        val = val[:idx].rstrip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str, str | None]:
    """Minimal zero-dependency YAML frontmatter parser with syntax checks."""
    cleaned = text.lstrip("\ufeff")
    lines = cleaned.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, cleaned, "missing opening '---' frontmatter fence"

    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None, cleaned, "missing closing '---' frontmatter fence"

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])
    data: dict[str, str] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if line[0].isspace():
            return None, body, f"unexpected indentation on frontmatter line {i + 2}: {line!r}"
        if ":" not in line:
            return None, body, f"malformed YAML line {i + 2} (missing ':'): {line!r}"

        key, raw_val = line.split(":", 1)
        key = key.strip()
        if not key:
            return None, body, f"empty YAML key on frontmatter line {i + 2}"
        val = raw_val.strip()

        if BLOCK_SCALAR_RE.match(val):
            block: list[str] = []
            i += 1
            while i < len(fm_lines) and (
                fm_lines[i].startswith((" ", "\t")) or fm_lines[i].strip() == ""
            ):
                block.append(fm_lines[i].strip())
                i += 1
            joiner = " " if val.startswith(">") else "\n"
            data[key] = joiner.join(part for part in block if part).strip()
        elif val == "":
            nested: list[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if nxt.strip() == "" or nxt.lstrip().startswith("#"):
                    i += 1
                    continue
                if nxt.startswith((" ", "\t")):
                    nested.append(nxt.strip())
                    i += 1
                    continue
                break
            data[key] = "; ".join(nested)
        else:
            parts = [_strip_inline_comment(val)]
            i += 1
            while i < len(fm_lines) and fm_lines[i].startswith((" ", "\t")) and fm_lines[i].strip():
                parts.append(_strip_inline_comment(fm_lines[i].strip()))
                i += 1
            data[key] = " ".join(p for p in parts if p).strip()
    return data, body, None


def _exact_case_exists(root: Path, md_dir: Path, rel_target: str) -> bool:
    """Verify every authored path segment matches actual on-disk case (important on Windows)."""
    raw_abs = Path(os.path.normpath(str(md_dir / rel_target)))
    try:
        rel_parts = raw_abs.relative_to(root).parts
    except ValueError:
        return False
    cur = root
    for part in rel_parts:
        if not cur.is_dir():
            return False
        entries = {p.name for p in cur.iterdir()}
        if part not in entries:
            return False
        cur = cur / part
    return True


def _strip_markdown_code(text: str) -> str:
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    text = re.sub(r"~~~.*?~~~", "", text, flags=re.DOTALL)
    text = re.sub(r"`[^`\n]+`", "", text)
    return text


def _normalize_md_target(raw_target: str) -> str:
    t = raw_target.strip()
    if t.startswith("<") and ">" in t:
        t = t[1 : t.index(">")].strip()
    else:
        # Strip optional CommonMark title after whitespace
        t = re.split(r"\s+", t, maxsplit=1)[0]
    t = t.split("#", 1)[0].split("?", 1)[0].strip()
    return unquote(t)


def _check_relative_links(md_path: Path, root: Path, errors: list[str]) -> int:
    try:
        text = md_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"Could not read Markdown file '{md_path}': {exc}")
        return 0

    stripped = _strip_markdown_code(text)
    count = 0
    for raw_target in MD_LINK_RE.findall(stripped):
        clean = _normalize_md_target(raw_target)
        if not clean:
            continue
        low = clean.lower()
        if low.startswith(("http://", "https://", "mailto:", "file://")):
            continue
        count += 1
        if "\\" in clean:
            errors.append(f"Non-portable backslash in relative link in {md_path}: '{raw_target}'")
            continue
        resolved = (md_path.parent / clean).resolve()
        if not resolved.is_relative_to(root):
            errors.append(f"Relative link escapes plugin root in {md_path}: '{raw_target}'")
            continue
        if not resolved.exists():
            errors.append(f"Broken relative link in {md_path}: '{raw_target}' -> {resolved}")
        elif not _exact_case_exists(root, md_path.parent, clean):
            errors.append(
                f"Case-mismatched relative link in {md_path} (breaks on Linux/macOS): '{raw_target}'"
            )
    return count


def validate_plugin(root: Path) -> dict[str, Any]:
    root = root.resolve()
    errors: list[str] = []
    warnings: list[str] = []

    if not root.is_dir():
        return {
            "ok": False,
            "errors": [f"Plugin root directory not found: {root}"],
            "warnings": [],
            "stats": {},
        }

    # 1. Validate cross-platform manifests
    manifests_parsed = 0
    manifest_names: dict[str, str] = {}
    manifest_versions: dict[str, str] = {}
    for rel in MANIFEST_PATHS:
        rel_key = rel.as_posix()
        full = root / rel
        if not full.is_file():
            errors.append(f"Missing required platform manifest: {rel_key}")
            continue
        try:
            raw_json = full.read_text(encoding="utf-8-sig")
            payload = json.loads(raw_json)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"Invalid manifest {rel_key}: {exc}")
            continue
        if not isinstance(payload, dict):
            errors.append(f"Manifest {rel_key} must be a JSON object, got {type(payload).__name__}.")
            continue
        manifests_parsed += 1
        name = payload.get("name", "")
        version = payload.get("version", "")
        if not isinstance(name, str) or not KEBAB_RE.match(name):
            errors.append(f"Manifest {rel_key} has invalid kebab-case 'name': {name!r}")
        else:
            manifest_names[rel_key] = name
        if not isinstance(version, str) or not SEMVER_RE.match(version):
            errors.append(f"Manifest {rel_key} has invalid SemVer 'version': {version!r}")
        else:
            manifest_versions[rel_key] = version
        desc = payload.get("description")
        if not isinstance(desc, str) or not desc.strip():
            warnings.append(f"Manifest {rel_key} is missing a non-empty string 'description'.")
        if PLACEHOLDER_RE.search(raw_json):
            errors.append(f"Unresolved placeholder found in manifest {rel_key}.")

    if len(set(manifest_names.values())) > 1:
        errors.append(f"Manifest name mismatch across platforms: {manifest_names}")
    if len(set(manifest_versions.values())) > 1:
        errors.append(f"Manifest version mismatch across platforms: {manifest_versions}")

    # 2. Validate Agent Skills standard compliance
    skills_dir = root / "skills"
    skill_names: set[str] = set()
    checked_links = 0
    if not skills_dir.is_dir():
        errors.append("Missing skills/ directory.")
    else:
        skill_folders = sorted(p for p in skills_dir.iterdir() if p.is_dir())
        if not skill_folders:
            errors.append("No skill subdirectories found under skills/.")
        for folder in skill_folders:
            skill_md = folder / "SKILL.md"
            if not skill_md.is_file():
                errors.append(f"Missing SKILL.md inside skills/{folder.name}/.")
                continue
            try:
                raw = skill_md.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError) as exc:
                errors.append(f"Could not read {skill_md}: {exc}")
                continue
            fm, _body, fm_err = parse_frontmatter(raw)
            if fm is None:
                errors.append(f"Invalid YAML frontmatter in {skill_md}: {fm_err}")
                continue
            s_name = fm.get("name", "")
            s_desc = fm.get("description", "")
            s_compat = fm.get("compatibility", "")
            if not s_name or not KEBAB_RE.match(s_name) or len(s_name) > 64:
                errors.append(f"Invalid frontmatter 'name' in {skill_md}: {s_name!r}")
            if s_name != folder.name:
                errors.append(
                    f"Skill frontmatter name '{s_name}' must match folder name '{folder.name}'."
                )
            if not s_desc or len(s_desc) > 1024:
                errors.append(
                    f"Invalid frontmatter 'description' in {skill_md} (len={len(s_desc)}; must be 1..1024)."
                )
            if len(s_compat) > 500:
                errors.append(
                    f"Frontmatter 'compatibility' in {skill_md} exceeds 500 chars (len={len(s_compat)})."
                )
            skill_names.add(folder.name)
            checked_links += _check_relative_links(skill_md, root, errors)
            if PLACEHOLDER_RE.search(raw):
                errors.append(f"Unresolved placeholder found in {skill_md}.")

            for ref_md in sorted(folder.rglob("*.md")):
                if ref_md == skill_md:
                    continue
                checked_links += _check_relative_links(ref_md, root, errors)
                try:
                    ref_text = ref_md.read_text(encoding="utf-8-sig")
                except (OSError, UnicodeDecodeError) as exc:
                    errors.append(f"Could not read {ref_md}: {exc}")
                    continue
                if PLACEHOLDER_RE.search(ref_text):
                    errors.append(f"Unresolved placeholder found in {ref_md}.")

    # 3. Validate slash commands
    commands_dir = root / "commands"
    command_count = 0
    if commands_dir.is_dir():
        for cmd_md in sorted(commands_dir.glob("*.md")):
            command_count += 1
            try:
                text = cmd_md.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError) as exc:
                errors.append(f"Could not read command {cmd_md}: {exc}")
                continue
            if not text.strip():
                errors.append(f"Command file is empty: {cmd_md}")
                continue
            cmd_fm, _cmd_body, cmd_fm_err = parse_frontmatter(text)
            if cmd_fm is not None and not cmd_fm.get("description", "").strip():
                errors.append(f"Command {cmd_md.name} frontmatter is missing 'description'.")
            elif cmd_fm is None and text.lstrip().startswith("---"):
                errors.append(f"Command {cmd_md.name} has malformed YAML frontmatter: {cmd_fm_err}")
            if skill_names and not any(
                re.search(rf"(?<![A-Za-z0-9_-]){re.escape(name)}(?![A-Za-z0-9_-])", text)
                for name in skill_names
            ):
                errors.append(
                    f"Command {cmd_md.name} does not reference any declared skill ({sorted(skill_names)})."
                )
            checked_links += _check_relative_links(cmd_md, root, errors)
            if PLACEHOLDER_RE.search(text):
                errors.append(f"Unresolved placeholder found in {cmd_md}.")

    # 4. Validate README links if present
    readme = root / "README.md"
    if readme.is_file():
        checked_links += _check_relative_links(readme, root, errors)
    else:
        warnings.append("README.md not found at plugin root.")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "stats": {
            "manifests_checked": manifests_parsed,
            "manifests_expected": len(MANIFEST_PATHS),
            "skills": sorted(skill_names),
            "commands": command_count,
            "relative_links_verified": checked_links,
        },
    }


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(description="Validate a portable multi-platform Agent Plugin.")
    ap.add_argument("plugin_root", nargs="?", type=Path, default=Path("."), help="Plugin root directory.")
    ap.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = ap.parse_args(argv)

    if not args.plugin_root.is_dir():
        print(f"ERROR: Plugin directory not found: {args.plugin_root}", file=sys.stderr)
        return 2

    result = validate_plugin(args.plugin_root)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        status = "PASS" if result["ok"] else "FAIL"
        print(f"[{status}] Plugin validation: {args.plugin_root.resolve()}")
        for err in result["errors"]:
            print(f"  ERROR: {err}")
        for warn in result["warnings"]:
            print(f"  WARN:  {warn}")
        st = result["stats"]
        print(
            f"  STATS: manifests={st['manifests_checked']}/{st['manifests_expected']}, "
            f"skills={st['skills']}, commands={st['commands']}, "
            f"links_verified={st['relative_links_verified']}"
        )

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
