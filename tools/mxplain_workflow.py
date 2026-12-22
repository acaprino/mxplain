"""MXplain's required audit and artifact attestations for the Mukade workflow."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import runpy
from typing import Any

AUTHOR = "html-explainer"
AUDIT = "explainer-verify"
ARTIFACT_KEY = "explainer_html"
LEDGER_KEY = "verification_ledger"
PASSING_VERDICTS = frozenset({"PASS", "PASS WITH FIXES"})
AUDIT_VERDICTS = PASSING_VERDICTS | {"NEEDS SOURCE"}
SIMULATION_PARITY = "simulation_math_parity"
_SCRIPTS = Path("scripts/mxplain-skills/skills/mxplain/scripts")
_VALIDATOR = _SCRIPTS / "validate_explainer.py"
_BROWSER_CHECK = _SCRIPTS / "check_visualize.py"
# Pages that passed in a browser, by digest: a new hand-over of the same bytes does not open them again.
_PASSED: dict[str, dict[str, Any]] = {}


def require_final_audit(selections: list[dict[str, Any]]) -> None:
    pending_author = False
    for selection in selections:
        capability = selection["capability"]
        if capability == AUTHOR:
            if pending_author:
                raise ValueError("Select explainer-verify for each HTML authoring step before the next authoring step")
            pending_author = True
        elif capability == AUDIT:
            pending_author = False
    if pending_author:
        raise ValueError("Select explainer-verify after html-explainer to verify its generated HTML")


def output_object(value: str, key: str) -> dict[str, Any]:
    try:
        data = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{key} must contain a JSON object") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{key} must contain a JSON object")
    return data


def artifact_path(output: dict[str, Any], project_root: Path) -> Path:
    value = output.get("html_path")
    if not isinstance(value, str) or not value.strip() or any(char in value for char in "\0\r\n"):
        raise ValueError("html_path must be the path of a nonempty local HTML file")
    path = (project_root / value).resolve()
    if path.suffix.lower() not in {".html", ".htm"} or not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"html_path must point to a nonempty local HTML file: {path}")
    return path


def verify_document(path: Path, package_root: Path, *, browser_audit: bool = False) -> tuple[str, bool]:
    validator = package_root / _VALIDATOR
    if not validator.is_file():
        raise ValueError("The packaged MXplain HTML validator is missing")
    digest = artifact_digest(path)
    stats = _PASSED.get(digest)
    if stats is None:
        result = runpy.run_path(str(validator))["validate_file"](path)
        if not result["ok"]:
            errors = "; ".join(result["errors"])
            raise ValueError(f"HTML validation failed for {path.name}: {errors}")
        stats = result["stats"]
    embedded_players = stats.get("embedded_players", 0)
    visualize_players = stats.get("visualize_players", 0)
    if browser_audit and embedded_players != visualize_players:
        raise ValueError("The audit requires the supported Visualize wrapper or a native visual for every embedded player")
    if browser_audit and visualize_players:
        checker = package_root / _BROWSER_CHECK
        if not checker.is_file():
            raise ValueError("The packaged Visualize browser checker is missing")
        check_file = runpy.run_path(str(checker))["check_file"]
        try:
            check_file(path)
        except RuntimeError as exc:
            raise ValueError(f"Visualize browser audit failed: {exc}") from exc
    if artifact_digest(path) != digest:
        raise ValueError("The HTML file changed while it was being validated; run validation again")
    if stats.get("browser") is not None:
        _PASSED[digest] = stats
    return digest, bool(embedded_players)


def artifact_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit_check_failures(
    required: list[str], conditions: dict[str, str], statuses: dict[str, str], embedded_player: bool
) -> list[str]:
    return [
        check for check in required
        if statuses.get(check) != "pass" and not (
            statuses.get(check) == "not-applicable"
            and check in conditions and (check != SIMULATION_PARITY or not embedded_player)
        )
    ]
