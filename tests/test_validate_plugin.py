import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_plugin


def create_minimal_plugin(base: Path, *, mismatch_name: bool = False, broken_link: bool = False) -> None:
    (base / ".claude-plugin").mkdir(parents=True)
    (base / "commands").mkdir()
    (base / "skills" / "demo-skill" / "references").mkdir(parents=True)

    plugin_name = "demo-plugin"
    (base / "plugin.json").write_text(
        json.dumps({"name": plugin_name, "version": "1.0.0", "description": "Demo"}),
        encoding="utf-8",
    )
    (base / ".claude-plugin" / "plugin.json").write_text(
        json.dumps(
            {
                "name": "other-name" if mismatch_name else plugin_name,
                "version": "1.0.0",
                "description": "Demo",
            }
        ),
        encoding="utf-8",
    )
    (base / "gemini-extension.json").write_text(
        json.dumps({"name": plugin_name, "version": "1.0.0", "description": "Demo"}),
        encoding="utf-8",
    )

    ref_target = "./references/missing.md" if broken_link else "./references/guide.md"
    (base / "skills" / "demo-skill" / "references" / "guide.md").write_text(
        "# Guide\nClean reference.\n", encoding="utf-8"
    )
    (base / "skills" / "demo-skill" / "SKILL.md").write_text(
        f"""---
name: demo-skill
description: Explains demo topics clearly. Use when asked to demo.
---

# Demo Skill

See [guide]({ref_target}).
""",
        encoding="utf-8",
    )
    (base / "commands" / "run.md").write_text(
        "---\ndescription: Run demo\n---\nUse `demo-skill` (`skills/demo-skill/SKILL.md`).\n",
        encoding="utf-8",
    )
    (base / "README.md").write_text(
        "# Demo Plugin\nSee [SKILL](skills/demo-skill/SKILL.md).\n", encoding="utf-8"
    )


class ValidatePluginTests(unittest.TestCase):
    def test_valid_plugin_passes_with_zero_warnings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            create_minimal_plugin(root)
            result = validate_plugin.validate_plugin(root)
            self.assertTrue(result["ok"], f"Unexpected errors: {result['errors']}")
            self.assertEqual(result["warnings"], [])

    def test_detects_manifest_name_mismatch_and_non_object_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            create_minimal_plugin(root, mismatch_name=True)
            result = validate_plugin.validate_plugin(root)
            self.assertFalse(result["ok"])
            self.assertTrue(any("mismatch" in e.lower() for e in result["errors"]))

            (root / "plugin.json").write_text("[]", encoding="utf-8")
            result2 = validate_plugin.validate_plugin(root)
            self.assertFalse(result2["ok"])
            self.assertTrue(any("json object" in e.lower() for e in result2["errors"]))

    def test_detects_broken_backslash_and_case_mismatched_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            create_minimal_plugin(root, broken_link=True)
            result = validate_plugin.validate_plugin(root)
            self.assertFalse(result["ok"])
            self.assertTrue(any("missing.md" in e for e in result["errors"]))

            skill_md = root / "skills" / "demo-skill" / "SKILL.md"
            skill_md.write_text(
                "---\nname: demo-skill\ndescription: Demo.\n---\nSee [g](references\\guide.md) and [c](./references/GUIDE.md).\n",
                encoding="utf-8",
            )
            result2 = validate_plugin.validate_plugin(root)
            self.assertFalse(result2["ok"])
            self.assertTrue(any("backslash" in e.lower() for e in result2["errors"]))
            self.assertTrue(any("case" in e.lower() or "broken" in e.lower() for e in result2["errors"]))

    def test_frontmatter_handles_utf8_bom_and_rejects_malformed_yaml(self):
        fm, _body, err = validate_plugin.parse_frontmatter(
            "\ufeff---\nname: demo-skill\ndescription: >-\n  Hello\n  world.\n---\nBody"
        )
        self.assertIsNone(err)
        self.assertEqual(fm["name"], "demo-skill")
        self.assertEqual(fm["description"], "Hello world.")

        fm_bad, _, err_bad = validate_plugin.parse_frontmatter(
            "---\nname: demo-skill\nnot_a_key_value_line\n---\nBody"
        )
        self.assertIsNone(fm_bad)
        self.assertIsNotNone(err_bad)

    def test_command_skill_reference_uses_token_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            create_minimal_plugin(root)
            (root / "commands" / "run.md").write_text(
                "---\ndescription: Run\n---\nUse `demo-skill-typo`.\n", encoding="utf-8"
            )
            result = validate_plugin.validate_plugin(root)
            self.assertFalse(result["ok"])
            self.assertTrue(any("does not reference" in e.lower() for e in result["errors"]))

    def test_real_repository_passes_plugin_validation_and_cli(self):
        script = ROOT / "scripts" / "validate_plugin.py"
        proc = subprocess.run(
            [sys.executable, str(script), str(ROOT), "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["warnings"], [])

        proc_missing = subprocess.run(
            [sys.executable, str(script), str(ROOT / "missing-dir")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc_missing.returncode, 2)


if __name__ == "__main__":
    unittest.main()
