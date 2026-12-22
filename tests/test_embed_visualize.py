import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "mxplain" / "scripts"
MARKER = "<!-- mxplain-visualize:demo -->"


class EmbedVisualizeTests(unittest.TestCase):
    def embed(self, body: str, folder: Path) -> tuple[subprocess.CompletedProcess[str], Path]:
        draft = folder / "draft.html"
        player = folder / "player.html"
        output = folder / "embedded.html"
        sample = (ROOT / "examples" / "transformer-attention.html").read_text(encoding="utf-8")
        mechanism = re.search(r'<section [^>]*data-layer="mechanism"[^>]*>', sample).end()
        draft.write_text(sample[:mechanism] + body + sample[mechanism:], encoding="utf-8")
        player.write_text("<!doctype html><html><head><title>Player</title></head><body>Demo</body></html>",
                          encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "embed_visualize.py"), str(draft), str(player), str(output),
             "--title", "Studio", "--open-label", "Open simulation", "--close-label", "Close simulation"],
            encoding="utf-8", capture_output=True, check=False,
        )
        return result, output

    def test_inserts_an_auditable_player_in_the_mechanism(self):
        with tempfile.TemporaryDirectory() as working:
            result, output = self.embed(MARKER, Path(working))
            self.assertEqual(result.returncode, 0, result.stderr)
            confirmed = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "validate_explainer.py"), str(output), "--json"],
                encoding="utf-8", capture_output=True, check=True,
            )
            stats = json.loads(confirmed.stdout)["stats"]
            self.assertEqual(stats["visualize_players"], 1)
            self.assertGreaterEqual(stats["svgs"] + stats["canvases"], 1)

    def test_rejects_slots_that_are_displayed_as_literal_text(self):
        for content in (
            f"<textarea>{MARKER}</textarea>",
            f'<TEXTAREA rows="3">{MARKER}</TEXTAREA>',
            f"<title>{MARKER}</title>",
            f"<xmp>{MARKER}</xmp>",
            f'<script type="application/json">{MARKER}</script>',
        ):
            with self.subTest(content=content), tempfile.TemporaryDirectory() as working:
                result, output = self.embed(content, Path(working))
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("must insert a Visualize iframe", result.stderr)
                self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
