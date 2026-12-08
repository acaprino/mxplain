import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from html import escape
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "skills" / "mxplain" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import validate_explainer


PLAYER_POLICY = (
    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
    "img-src data: blob:; media-src data: blob:; font-src data:; connect-src 'none'; "
    "object-src 'none'; base-uri 'none'; form-action 'none'"
)


def build_player(body: str, *, head: str = "", policy: str | None = PLAYER_POLICY) -> str:
    csp = (
        f'<meta http-equiv="Content-Security-Policy" content="{escape(policy, quote=True)}">'
        if policy is not None
        else ""
    )
    return f'<!doctype html><html lang="en"><head>{head}{csp}</head><body>{body}</body></html>'


def embed_player(document: str, *, attributes: str = 'title="Simulation" sandbox="allow-scripts"') -> str:
    return f'<iframe {attributes} srcdoc="{escape(document, quote=True)}"></iframe>'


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
    player = overrides.get("player", "")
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
      {player}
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

    def test_accepts_a_titled_offline_player_in_an_inert_template(self):
        body = (
            '<h1>Simulation</h1><svg><use href="#arrow"></use></svg>'
            '<img src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==" alt="">'
        )
        iframe = embed_player(
            build_player(body),
            attributes='title="Simulation" sandbox="allow-scripts" data-mxplain-visualize',
        )
        content = f"<template>{iframe}</template>"
        result = validate_explainer.validate_html(build_valid_html(player=content), check_js=False)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["stats"]["embedded_players"], 1)
        self.assertEqual(result["stats"]["visualize_players"], 1)

    def test_iframe_requires_inline_document_title_and_restricted_sandbox(self):
        document = build_player("<p>Simulation</p>")
        cases = (
            ('<iframe src="./player.html"></iframe>', "srcdoc"),
            ('<iframe src="https://example.test/player.html"></iframe>', "srcdoc"),
            (embed_player(document, attributes='sandbox="allow-scripts"'), "title"),
            (embed_player(document, attributes='title="Simulation"'), "sandbox"),
            (embed_player(document, attributes='title="Simulation" sandbox="allow-scripts allow-same-origin"'), "sandbox"),
            (embed_player(document, attributes='title="Simulation" sandbox="allow-scripts" src="./player.html"'), "src"),
            (embed_player(document, attributes='title="Simulation" sandbox="allow-scripts" sandbox=""'), "duplicate"),
            (embed_player(document, attributes='title="Simulation" sandbox="allow-scripts" allow="geolocation"'), "permissions"),
        )
        for iframe, error in cases:
            with self.subTest(error=error, iframe=iframe[:80]):
                result = validate_explainer.validate_html(build_valid_html(player=iframe), check_js=False)
                self.assertFalse(result["ok"])
                self.assertIn(error, " ".join(result["errors"]).lower())

    def test_checks_resources_inside_srcdoc(self):
        cases = (
            ('<img src="https://example.test/asset.png">', "asset.png"),
            ('<track src="./captions.vtt">', "captions.vtt"),
            ('<img srcset="./fallback.png 2x">', "srcset"),
            ('<link rel="stylesheet" href="./player.css">', "player.css"),
            ('<style>@import "./player.css";</style>', "@import"),
            ('<style>div { background-image: url("./bg.png"); }</style>', "bg.png"),
            ('<div style="background: url(https://example.test/bg.png)">Hi</div>', "bg.png"),
            ('<svg><image href="./picture.svg"></image></svg>', "picture.svg"),
            ('<script src="./player.js"></script>', "player.js"),
            ('<iframe src="./nested.html"></iframe>', "nested"),
            ('<a href="./chapter.html">Another page</a>', "chapter.html"),
            ('<button onclick="doSomething()">Action</button>', "onclick"),
        )
        for body, error in cases:
            with self.subTest(body=body):
                result = validate_explainer.validate_html(
                    build_valid_html(player=embed_player(build_player(body))), check_js=False
                )
                self.assertFalse(result["ok"])
                self.assertIn(error, " ".join(result["errors"]))

    def test_requires_offline_csp_before_player_resources(self):
        cases = (
            build_player("<p>Simulation</p>", policy=None),
            build_player("<p>Simulation</p>", policy="default-src https:"),
            build_player("<p>Simulation</p>", head="<script>let earlier = true;</script>"),
            build_player("<p>Simulation</p>").replace("<head>", "<head><title>").replace("</head>", "</title></head>"),
        )
        for document in cases:
            with self.subTest(document=document[:100]):
                result = validate_explainer.validate_html(
                    build_valid_html(player=embed_player(document)), check_js=False
                )
                self.assertFalse(result["ok"])
                self.assertIn("Content-Security-Policy", " ".join(result["errors"]))

    def test_iframe_fallback_does_not_count_as_the_parent_visual(self):
        iframe = embed_player(build_player("<canvas></canvas>")).replace(
            "</iframe>", "<canvas></canvas></iframe>"
        )
        result = validate_explainer.validate_html(build_valid_html(svg_block=iframe), check_js=False)
        self.assertFalse(result["ok"])
        self.assertIn("Missing operable visual figure", " ".join(result["errors"]))

    def test_player_js_check_cannot_be_skipped(self):
        page = build_valid_html(player=embed_player(build_player("<script>const step = 1;</script>")))
        with mock.patch("validate_explainer.shutil.which", return_value=None):
            result = validate_explainer.validate_html(page)
        self.assertFalse(result["ok"])
        self.assertIn("Node.js not found", " ".join(result["errors"]))
        result = validate_explainer.validate_html(page, check_js=False)
        self.assertFalse(result["ok"])
        self.assertIn("cannot be skipped", " ".join(result["errors"]))

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to exercise real syntax checking")
    def test_checks_player_js_syntax_without_requiring_outer_explainer_elements(self):
        document = build_player('<script type="module">const step = 1;</script>')
        valid = validate_explainer.validate_html(build_valid_html(player=embed_player(document)))
        invalid = validate_explainer.validate_html(
            build_valid_html(player=embed_player(document.replace("= 1", "= ")))
        )
        self.assertTrue(valid["ok"], valid["errors"])
        self.assertFalse(invalid["ok"])
        errors = " ".join(invalid["errors"])
        self.assertIn("Embedded player #1", errors)
        self.assertIn("SyntaxError", errors)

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
