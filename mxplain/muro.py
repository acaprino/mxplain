from pathlib import Path
import sys
sys.dont_write_bytecode = True  # A workspace-installed skill must leave its files untouched.
package = Path(__file__).resolve().parent
if not (package / "ROUTER.md").is_file() and package.name in {"claude-code", "codex", "pi", "opencode", "hermes", "antigravity", "vscode-copilot"} and (package.parent.parent / "ROUTER.md").is_file():
    package = package.parent.parent
archive = package / 'adapters/claude-code/skills/mxplain/muro-runtime.zip'
if not archive.is_file() and not (package / "muro" / "runtime.py").is_file():
    raise SystemExit(f"Missing packaged Muro runtime in {package}")
sys.path.insert(0, str(archive if archive.is_file() else package))
from muro.runtime import runtime_main
raise SystemExit(runtime_main(["--package", str(package), *sys.argv[1:]]))
