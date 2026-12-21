"""Rebuild an MXplain .mp, including its workflow policy and offline player tools."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
MUKADE_REVISION = "da9a3364ee2f5169f04e7e2c20011b1fa0adb786"
DEFAULT_OPERATION = "Rebuild MXplain with audit and player tools"
PLAYER_TOOLS = ("validate_explainer.py", "embed_visualize.py", "check_visualize.py", "visualize_venturi.mjs")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def stage_factory(mukade_repository: Path, temporary: Path) -> Path:
    pin_archive = temporary / "factory.zip"
    # Archive from the root so .gitattributes preserves vendored bytes on Windows.
    subprocess.run(
        ["git", "-C", str(mukade_repository), "archive", "--format=zip", f"--output={pin_archive}",
         MUKADE_REVISION, "factory/mukade", "factory/prompts", "factory/LICENSE"],
        check=True,
    )
    with ZipFile(pin_archive) as archive:
        archive.extractall(temporary)
    return temporary / "factory"


def stage_mxplain(work: Path, factory: Path) -> None:
    metadata = json.loads((work / "project.json").read_text(encoding="utf-8"))
    if metadata["slug"] != "mxplain":
        raise ValueError("The draft must be an unpacked MXplain project.")
    runtime = work / "mukade"
    shutil.copytree(factory / "mukade", runtime)
    for name in ("runtime.py", "routing.py"):
        file = runtime / name
        file.write_bytes(file.read_bytes().replace(b"\r\n", b"\n"))
    subprocess.run(["git", "apply", str(ROOT / "tools" / "mukade-mxplain.patch")], cwd=work, check=True)
    shutil.copyfile(ROOT / "tools" / "mxplain_workflow.py", runtime / "mxplain_workflow.py")
    shutil.copyfile(factory / "LICENSE", runtime / "MUKADE-LICENSE")
    assets = work / "capabilities" / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    for name in PLAYER_TOOLS:
        shutil.copyfile(ROOT / "skills" / "mxplain" / "scripts" / name, assets / name)


def save_candidate(candidate: Path, output: Path, extension_before: bytes | None) -> None:
    """Keep the store's Gemini version aligned. A trial output only writes its archive."""
    if extension_before is None:
        os.replace(candidate, output)
        return
    extension = ROOT / "gemini-extension.json"
    manifest = json.loads(extension_before)
    if manifest.get("name") != "mxplain":
        raise ValueError("Unexpected Gemini extension identity")
    with ZipFile(candidate) as package:
        manifest["version"] = json.loads(package.read("project.json"))["version"]
    updated = candidate.parent / "gemini-extension.json"
    updated.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    backup = candidate.parent / "previous-extension.json"
    if extension.read_bytes() != extension_before:
        raise RuntimeError("The Gemini extension changed while the package was being built.")
    shutil.copy2(extension, backup)
    os.replace(updated, extension)
    try:
        os.replace(candidate, output)
    except OSError:
        os.replace(backup, extension)
        raise


def build(
    base: Path, output: Path, mukade_repository: Path, draft: Path | None, step: str,
    operation: str = DEFAULT_OPERATION, summary: Path | None = None,
) -> None:
    original_digest = sha256(base)
    if output != base and output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    extension_before = (ROOT / "gemini-extension.json").read_bytes() if output == ROOT / "mxplain.mp" else None
    with tempfile.TemporaryDirectory(prefix="mxplain-build-", dir=output.parent) as folder:
        temporary = Path(folder)
        factory = stage_factory(mukade_repository, temporary)
        env = dict(os.environ, TEMP=folder, TMP=folder)

        def mukade(*args: str) -> None:
            subprocess.run([sys.executable, "-B", "-m", "mukade", "project", *args],
                           cwd=factory, env=env, check=True)

        candidate = temporary / "mxplain.mp"
        shutil.copyfile(base, candidate)
        work = temporary / "work"
        if draft is None:
            mukade("unpack", str(candidate), "--out", str(work))
        else:
            shutil.copytree(draft, work, ignore=shutil.ignore_patterns(
                ".mukade", "mukade", ".muro", "muro", "inputs", "release"))
        stage_mxplain(work, factory)
        mukade("commit", str(work), "--out", str(candidate), "--expect-digest", original_digest,
               "--packaged-inputs", "--step", step, "--operation", operation,
               *(("--summary", str(summary)) if summary else ()))
        mukade("verify", str(candidate), "--cache", str(temporary / "verify-cache"))
        if sha256(base) != original_digest or (output != base and output.exists()):
            raise RuntimeError("The input or output changed while the package was being built.")
        save_candidate(candidate, output, extension_before)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mukade-repo", "--muro-repo", type=Path, required=True,
                        help="Mukade checkout containing the pinned factory commit")
    parser.add_argument("--base", type=Path, default=ROOT / "mxplain.mp")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--draft", type=Path, help="Unpacked MXplain project containing optional capability edits")
    parser.add_argument("--step", default="none", choices=("none", "patch", "minor", "major"))
    parser.add_argument("--operation", default=DEFAULT_OPERATION, help="What this build did, for the project's history")
    parser.add_argument("--summary", type=Path, help="Markdown file with the changelog text of this version")
    args = parser.parse_args(argv)
    try:
        base = args.base.resolve(strict=True)
        output = args.output.resolve() if args.output else base
        summary = args.summary.resolve(strict=True) if args.summary else None
        build(base, output, args.mukade_repo.resolve(strict=True), args.draft, args.step, args.operation, summary)
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"MXplain build: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
