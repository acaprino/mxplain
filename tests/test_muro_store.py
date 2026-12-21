import json
import os
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MuroStoreTests(unittest.TestCase):
    def test_store_layout_and_marketplaces_ready_for_claude_codex_gemini(self):
        mp_file = ROOT / "mxplain.mp"
        self.assertTrue(mp_file.is_file(), "mxplain.mp must exist at repository root")
        with zipfile.ZipFile(mp_file) as archive:
            names = archive.namelist()
            self.assertEqual(names[0], "mimetype")
            self.assertEqual(
                archive.read("mimetype").decode("utf-8").strip(),
                "application/vnd.mukade.project+zip",
            )
            packaged_version = json.loads(archive.read("project.json"))["version"]
            self.assertIn("sources.json", names)
            self.assertIn("release/mxplain/adapters/claude-code/.claude-plugin/plugin.json", names)
            self.assertIn("release/mxplain/adapters/codex/.codex-plugin/plugin.json", names)
            self.assertIn("release/mxplain/adapters/antigravity/plugin.json", names)

        # Claude Code marketplace
        claude_mp = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(claude_mp["name"], "mxplain")
        self.assertEqual(claude_mp["plugins"][0]["source"], "./mxplain/adapters/claude-code")
        self.assertFalse((ROOT / ".claude-plugin" / "plugin.json").exists())

        # Codex marketplace
        codex_mp = json.loads((ROOT / ".agents" / "plugins" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(codex_mp["name"], "mxplain")
        self.assertEqual(codex_mp["plugins"][0]["source"]["path"], "./mxplain/adapters/codex")

        # Each marketplace source resolves to an installable plugin manifest.
        adapters = ROOT / "mxplain" / "adapters"
        for manifest in ("claude-code/.claude-plugin/plugin.json", "codex/.codex-plugin/plugin.json",
                         "antigravity/plugin.json"):
            self.assertTrue((adapters / manifest).is_file(), manifest)

        # Gemini CLI root extension
        gemini_ext = json.loads((ROOT / "gemini-extension.json").read_text(encoding="utf-8"))
        self.assertEqual(gemini_ext["name"], "mxplain")
        self.assertEqual(gemini_ext["version"], packaged_version)

        # Store release workflow
        workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        from tools.build_mxplain import MUKADE_REVISION
        self.assertIn(f"acaprino/mukade/.github/workflows/project-store.yml@{MUKADE_REVISION}\n", workflow)
        self.assertIn(f"mukade_ref: {MUKADE_REVISION}\n", workflow)

    def test_unpacked_muro_project_metadata_and_catalog(self):
        project_env = os.environ.get("MURO_PROJECT")
        if not project_env:
            self.skipTest("MURO_PROJECT not set")
        unpacked = Path(project_env)
        meta = json.loads((unpacked / "project.json").read_text(encoding="utf-8"))
        sources = json.loads((unpacked / "sources.json").read_text(encoding="utf-8"))
        entries = json.loads((unpacked / "entries.json").read_text(encoding="utf-8"))

        self.assertEqual(meta["slug"], "mxplain")
        self.assertEqual(meta["name"], "MXplain")
        self.assertEqual(meta["repository"]["url"], "https://github.com/acaprino/mxplain")
        self.assertEqual(meta["repository"]["branch"], "main")
        self.assertEqual(meta["repository"]["tag_prefix"], "mxplain-v")
        self.assertEqual(sources["plugin"]["slug"], "mxplain")
        self.assertEqual(
            {e["name"] for e in entries["entries"]},
            {"mxplain-explain", "mxplain-codebase", "mxplain-verify"},
        )
        for cap in ("codebase-explainer", "html-explainer", "explainer-verify"):
            self.assertTrue((unpacked / "capabilities" / f"{cap}.md").is_file(), cap)
        self.assertFalse((unpacked / "capabilities" / "text-humanize.md").exists())


if __name__ == "__main__":
    unittest.main()
