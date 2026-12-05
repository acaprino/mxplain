import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "skills" / "mxplain" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import validate_explainer


def build_valid_html(**overrides) -> str:
    extra_head = overrides.get("extra_head", "")
    extra_style = overrides.get(
        "extra_style",
        """
        :root { --accent: #0369A1; }
        :focus-visible { outline: 2px solid var(--accent); }
        .tabular { font-variant-numeric: tabular-nums; }
        @media (prefers-reduced-motion: reduce) { * { transition: none; } }
        """,
    )
    tldr_p = overrides.get(
        "tldr_p",
        "Attention lets each token weigh every other token directly in parallel. It replaces sequential memory bottlenecks with direct weighted lookup.",
    )
    svg_block = overrides.get(
        "svg_block",
        '<svg id="demo-svg" viewBox="0 0 200 80" role="img" aria-labelledby="demo-svg-title demo-svg-desc"><title id="demo-svg-title">Attention weights</title><desc id="demo-svg-desc">Weights across tokens.</desc><rect x="20" y="20" width="80" height="40"/></svg>',
    )
    table_block = overrides.get(
        "table_block",
        "<table><thead><tr><th>Criterion</th><th>Attention</th><th>RNN</th></tr></thead><tbody><tr><th>Parallelism</th><td>Full</td><td>Sequential</td></tr></tbody></table>",
    )
    script_tag = overrides.get(
        "script_tag",
        "<script>(() => { const x = 1 + 1; console.log(x); })();</script>",
    )
    verification_block = overrides.get(
        "verification_block",
        '<footer data-mxplain="verification"><strong>Verification Ledger</strong><span>Verified: 5</span></footer>',
    )
    headings = overrides.get("headings", "<h1>Transformer Attention</h1>")
    details_block = overrides.get(
        "details_block",
        "<details><summary>Prerequisites</summary><p>Dot products measure alignment.</p></details>",
    )

    return f"""<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Transformer Attention</title>
  {extra_head}
  <style>{extra_style}</style>
</head>
<body>
  <main>
    {headings}
    <section data-layer="tldr">
      <h2>Context and core</h2>
      <p>{tldr_p}</p>
      <div data-mxplain="context"><p>Impacted feature and scope.</p></div>
      {details_block}
    </section>
    <section data-layer="analogy">
      <h2>Example</h2>
      <span class="badge badge-analogy">Analogy</span>
      <p>Think of a weighted lookup table across words in a sentence.</p>
    </section>
    <section data-layer="mechanism">
      <h2>Mechanism</h2>
      <p>Compute dot products, scale by square root of dimension, apply softmax.</p>
      <button type="button">Step 1</button>
      {svg_block}
      {table_block}
    </section>
    {verification_block}
  </main>
  {script_tag}
</body>
</html>"""


class ValidateExplainerTests(unittest.TestCase):
    def test_valid_explainer_passes_with_zero_errors_and_warnings(self):
        result = validate_explainer.validate_html(build_valid_html(), check_js=True)
        self.assertTrue(result["ok"], f"Unexpected errors: {result['errors']}")
        self.assertEqual(result["errors"], [])
        if shutil.which("node"):
            self.assertEqual(result["warnings"], [])

    def test_rejects_external_and_relative_dependencies_including_css_import(self):
        html = build_valid_html(
            extra_head=(
                '<link rel="stylesheet" href="https://cdn.example.com/a.css">'
                '<script src="./local.js"></script>'
            ),
            extra_style=(
                '@import url("https://fonts.example.com/f.css"); '
                ':focus-visible { outline: 2px solid #0369A1; } '
                '.t { font-variant-numeric: tabular-nums; } '
                '@media (prefers-reduced-motion: reduce) {}'
            ),
        )
        result = validate_explainer.validate_html(html, check_js=False)
        self.assertFalse(result["ok"])
        self.assertTrue(any("a.css" in e for e in result["errors"]))
        self.assertTrue(any("local.js" in e for e in result["errors"]))
        self.assertTrue(any("@import" in e for e in result["errors"]))

    def test_flags_wall_of_text_even_with_unclosed_html5_p_tags(self):
        long_text = " ".join(["word"] * 120)
        html = build_valid_html(tldr_p=f"Short lead<p>{long_text}")
        res = validate_explainer.validate_html(html, check_js=False)
        self.assertFalse(res["ok"])
        self.assertTrue(any("120 words" in e for e in res["errors"]))

        warn_p = " ".join(["word"] * 85)
        warn_res = validate_explainer.validate_html(build_valid_html(tldr_p=warn_p), check_js=False)
        self.assertTrue(warn_res["ok"])
        self.assertTrue(any("85 words" in w for w in warn_res["warnings"]))

    def test_catches_placeholders_in_attributes_and_scripts(self):
        html = build_valid_html(
            svg_block='<svg viewBox="0 0 100 50" role="img" aria-label="{{SVG_DESC}}"></svg>',
            script_tag='<script>(() => { const msg = "TODO: fill"; return msg; })();</script>',
        )
        result = validate_explainer.validate_html(html, check_js=False)
        self.assertFalse(result["ok"])
        joined = " ".join(result["errors"])
        self.assertIn("{{SVG_DESC}}", joined)
        self.assertIn("TODO:", joined)

    def test_js_syntax_check_reports_real_syntax_error_and_ignores_json_scripts(self):
        json_ok = build_valid_html(
            script_tag='<script type="application/json">{"k": 1}</script>'
        )
        self.assertTrue(validate_explainer.validate_html(json_ok, check_js=True)["ok"])

        if shutil.which("node"):
            bad = build_valid_html(script_tag="<script>(() => { const x = ; })();</script>")
            res = validate_explainer.validate_html(bad, check_js=True)
            self.assertFalse(res["ok"])
            self.assertTrue(any("SyntaxError" in e for e in res["errors"]), res["errors"])

        with mock.patch("validate_explainer.shutil.which", return_value=None):
            res = validate_explainer.validate_html(build_valid_html(), check_js=True)
            self.assertTrue(res["ok"])
            self.assertTrue(any("Node.js not found" in w for w in res["warnings"]))

    def test_rejects_decorative_only_svg_and_leading_non_h1_heading(self):
        html = build_valid_html(
            svg_block='<svg aria-hidden="true" viewBox="0 0 10 10"></svg>',
            headings="<h3>Premature</h3><h1>Title</h1>",
        )
        result = validate_explainer.validate_html(html, check_js=False)
        self.assertFalse(result["ok"])
        joined = " ".join(result["errors"]).lower()
        self.assertIn("non-decorative", joined)
        self.assertIn("first heading", joined)

    def test_rejects_commented_out_css_rules_and_unlabeled_button(self):
        html = build_valid_html(
            extra_style="/* :focus-visible prefers-reduced-motion */ :root { --accent: #0369A1; }",
            svg_block='<button type="button"><span aria-hidden="true">×</span></button><svg viewBox="0 0 10 10" role="img" aria-label="Ok"></svg>',
        )
        result = validate_explainer.validate_html(html, check_js=False)
        self.assertFalse(result["ok"])
        joined = " ".join(result["errors"]).lower()
        self.assertIn("focus-visible", joined)
        self.assertIn("prefers-reduced-motion", joined)
        self.assertIn("<button>", joined)

    def test_rejects_duplicate_ids_bare_svg_title_id_and_mermaid_blocks(self):
        html = build_valid_html(
            svg_block=(
                '<div class="mermaid">graph LR; A-->B</div>'
                '<svg viewBox="0 0 200 80" role="img" aria-labelledby="title desc">'
                '<title id="title">Bare ID</title><desc id="desc">Bad</desc>'
                '<rect id="dup" x="10" y="10" width="60" height="36"/>'
                '<rect id="dup" x="90" y="10" width="60" height="36"/></svg>'
            )
        )
        result = validate_explainer.validate_html(html, check_js=False)
        self.assertFalse(result["ok"])
        joined = " ".join(result["errors"]).lower()
        self.assertIn("duplicate id", joined)
        self.assertIn("bare", joined)
        self.assertIn("mermaid", joined)

    def test_warns_on_diagonal_svg_line_and_node_budget_overrun(self):
        boxes = "".join(
            f'<rect x="{i * 60}" y="20" width="52" height="36"/>' for i in range(10)
        )
        html = build_valid_html(
            svg_block=(
                '<svg id="busy-svg" viewBox="0 0 640 160" role="img" aria-labelledby="busy-svg-title">'
                '<title id="busy-svg-title">Busy graph</title>'
                '<line x1="20" y1="20" x2="180" y2="120"/>'
                f"{boxes}</svg>"
            )
        )
        result = validate_explainer.validate_html(html, check_js=False)
        self.assertTrue(result["ok"], result["errors"])
        joined_w = " ".join(result["warnings"]).lower()
        self.assertIn("diagonal", joined_w)
        self.assertIn("complexity budget", joined_w)

    def test_warns_on_prose_em_dash_connectors(self):
        html = build_valid_html(
            tldr_p="Attention connects tokens directly — without sequential bottlenecks — in one pass."
        )
        result = validate_explainer.validate_html(html, check_js=False)
        self.assertTrue(result["ok"])
        self.assertTrue(any("dash-connector" in w.lower() for w in result["warnings"]))

    def test_rejects_missing_context_block(self):
        html = build_valid_html().replace('data-mxplain="context"', "")
        result = validate_explainer.validate_html(html, check_js=False)
        self.assertFalse(result["ok"])
        self.assertTrue(any("context" in e.lower() for e in result["errors"]))

    def test_cli_exit_codes_and_live_example_regression(self):
        script = SCRIPTS_DIR / "validate_explainer.py"
        example = ROOT / "examples" / "transformer-attention.html"

        proc_ok = subprocess.run(
            [sys.executable, str(script), str(example), "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout + proc_ok.stderr)
        payload = json.loads(proc_ok.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["errors"], [])

        proc_missing = subprocess.run(
            [sys.executable, str(script), str(ROOT / "does-not-exist.html")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc_missing.returncode, 2)

        with tempfile.TemporaryDirectory() as tmp:
            bad_file = Path(tmp) / "bad.html"
            bad_file.write_text("<html><body>empty</body></html>", encoding="utf-8")
            proc_fail = subprocess.run(
                [sys.executable, str(script), str(bad_file)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc_fail.returncode, 1)


if __name__ == "__main__":
    unittest.main()
