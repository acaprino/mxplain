from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import types
import unittest
from html import escape
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "skills" / "mxplain" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import check_visualize
import embed_visualize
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
    controls = overrides.get("controls", '<button type="button">Step 1</button>')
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
      {controls}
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

    def test_warns_until_the_claim_check_is_recorded(self):
        block = '<footer data-mxplain="verification" data-audit="{}"><p>Sources</p></footer>'
        pending = validate_explainer.validate_html(build_valid_html(verification_block=block.format("pending")), check_js=False)
        recorded = validate_explainer.validate_html(build_valid_html(verification_block=block.format("done")), check_js=False)
        self.assertTrue(pending["ok"], pending["errors"])
        self.assertEqual(len(pending["warnings"]), 1, pending["warnings"])
        self.assertIn("data-audit='pending'", pending["warnings"][0])
        self.assertEqual(recorded["warnings"], [])

    def test_validate_html_only_reads_the_text(self):
        with mock.patch("validate_explainer.find_browser", side_effect=AssertionError("validate_html looked for a browser")):
            result = validate_explainer.validate_html(build_valid_html(), check_js=False)
        self.assertNotIn("browser", result["stats"])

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


def page_with(script: str = "", **parts: str) -> str:
    """A valid page with this script, where $ finds an element by its id."""
    return build_valid_html(
        script_tag=f"<script>(() => {{ const $ = id => document.getElementById(id);\n{script}\n}})();</script>", **parts
    )


class BrowserRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if validate_explainer.find_browser() is None:
            raise unittest.SkipTest("Chrome, Edge or Chromium is needed to open the pages")

    def check(self, page: str, *, check_js: bool = False) -> dict:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "page.html"
            path.write_text(page, encoding="utf-8")
            result = validate_explainer.validate_file(path, check_js=check_js)
        self.assertIsNotNone(result["stats"]["browser"], result["warnings"])
        return result

    def test_a_figure_that_works_gives_no_errors_and_no_warnings(self):
        result = self.check(page_with(
            controls="""
            <label>Retries: <span id="now"></span> <input id="retries" type="range" min="1" max="6" value="3"></label>
            <label>Cap <input id="cap" type="number" min="1" max="32" value="8"></label>
            <label>Unit <select id="unit"><option value="1">s</option><option value="1000">ms</option></select></label>
            <label><input id="jitter" type="checkbox"> Jitter</label>
            <button type="button" id="next">Next</button>
            <p id="out"></p>
            <div style="overflow-x: auto"><p style="width: 900px">A timeline scrolls in its own box</p></div>
            <style>@keyframes run { to { transform: translateX(900px) } } #ball { animation: run 2s forwards paused }</style>
            <p id="ball">It waits for its button</p>
            """,
            script="""
            let step = 0;
            const draw = () => {
              const wait = Math.min(2 ** $('retries').value, $('cap').value) * $('unit').value;
              $('now').textContent = $('retries').value;
              $('out').textContent = `Step ${step}: ${wait}${$('jitter').checked ? ' and jitter' : ''}`;
            };
            for (const id of ['retries', 'cap', 'unit', 'jitter']) $(id).addEventListener('input', draw);
            $('next').addEventListener('click', () => { step = (step + 1) % 3; draw(); });
            draw();
            """,
            svg_block='<svg viewBox="0 0 320 40" style="width: 100%; min-width: 320px" role="img" aria-label="Waits">'
                      '<text y="20" font-size="12">First wait</text></svg>',
        ))
        self.assertEqual((result["errors"], result["warnings"]), ([], []))
        measures = result["stats"]["browser"]
        self.assertEqual(measures["overflow_at_390"], 0)
        self.assertEqual((measures["svg_labels"], measures["svg_labels_under_11"]), (1, 0))
        self.assertAlmostEqual(measures["smallest_svg_label"], 12 * 374 / 320, delta=0.1)
        self.assertLess(measures["first_control_bottom"], 900)
        self.assertEqual((measures["controls_used"], measures["controls_without_effect"]), (5, []))

    def test_reports_a_script_error_at_load_once_with_its_line(self):
        page = page_with(script="$('missing').addEventListener('click', () => {});")
        errors = self.check(page)["errors"]
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("TypeError", errors[0])
        self.assertIn("when the page opens", errors[0])
        self.assertIn(f"line {page[:page.index('missing')].count(chr(10)) + 1})", errors[0])

    @unittest.skipUnless(shutil.which("node"), "Node.js is required for the syntax check")
    def test_reports_a_syntax_error_once_although_node_and_the_browser_both_see_it(self):
        errors = self.check(page_with(script="const x = ;"), check_js=True)["errors"]
        self.assertEqual(len(errors), 1, errors)

    def test_names_the_control_that_raises_a_script_error(self):
        errors = self.check(page_with(
            controls='<label>Cap <input id="cap" type="range" min="1" max="32" value="8"></label>'
                     '<button type="button" id="load">Load</button>',
            script="""
            $('cap').addEventListener('input', () => { if ($('cap').value > 30) throw new RangeError('cap too high'); });
            $('load').addEventListener('click', async () => { throw new Error('no data'); });
            """,
        ))["errors"]
        self.assertEqual(len(errors), 2, errors)
        self.assertIn("'Cap'", next(error for error in errors if "RangeError: cap too high" in error))
        self.assertIn("'Load'", next(error for error in errors if "Error: no data" in error))

    def test_names_the_element_that_makes_a_phone_scroll_sideways(self):
        result = self.check(page_with(
            controls='<button type="button">Step 1</button>'
                     '<div style="display: grid"><div><pre id="log" style="width: 700px"><code>a long line</code></pre></div></div>'
                     '<div id="own-scroll" style="overflow-x: auto"><p style="width: 1500px">A timeline</p></div>',
        ))
        self.assertFalse(result["ok"])
        self.assertEqual(len(result["errors"]), 1, result["errors"])
        self.assertIn("Sideways overflow of 318 pixels", result["errors"][0])
        self.assertIn('because of <pre id="log">', result["errors"][0])
        self.assertEqual(result["stats"]["browser"]["overflow_at_390"], 318)

    def test_finds_what_is_too_wide_when_no_single_box_is(self):
        cell = "<td style='min-width: 90px'>cell</td>"
        for name, controls in (
            ('<table class="wide">', f'<table class="wide"><tr>{cell * 9}</tr></table>'),
            ("<p> 'xxxxxxxxxx", f"<p>{'x' * 200} and <b>more</b></p>"),
            ('<pre id="one">', '<pre id="one" style="width: 600px">a</pre><pre id="two" style="width: 600px">b</pre>'),
            ('<div class="row">', f"""<div class="row" style="display: flex">{'<div style="flex: none; width: 250px">Box</div>' * 2}</div>"""),
        ):
            with self.subTest(name=name):
                errors = self.check(page_with(controls=f'<button type="button">Step 1</button>{controls}'))["errors"]
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(f"because of {name}", errors[0])

    def test_goes_on_with_the_phone_after_an_overflow(self):
        errors = self.check(page_with(
            controls='<button type="button" id="go">Go</button><p id="wide" style="width: 700px">Wide</p>',
            script="$('go').addEventListener('click', () => { if (innerWidth < 500) throw new Error('only on a phone'); });",
        ))["errors"]
        self.assertEqual(len(errors), 2, errors)
        self.assertIn("only on a phone", errors[0])

    def test_sees_sideways_scrolling_that_only_one_state_of_a_control_causes(self):
        errors = self.check(page_with(
            controls='<label>Load <input id="load" type="range" min="1" max="9" value="1"></label>'
                     '<button type="button" id="shrink">Shrink</button><div id="bar" style="width: 100px">Load</div>',
            script="""
            $('load').addEventListener('input', () => { $('bar').style.width = $('load').value * 100 + 'px'; });
            $('shrink').addEventListener('click', () => { $('bar').style.width = '100px'; });
            """,
        ))["errors"]
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("'Load'", errors[0])
        self.assertIn('<div id="bar">', errors[0])

    def test_waits_until_something_has_slid_in(self):
        result = self.check(page_with(
            controls="""
            <style>@keyframes in { from { transform: translateX(900px) } } .in { animation: in 60s }</style>
            <p class="in">At the start</p> <details><summary>More</summary><p class="in">When it opens</p></details>
            <button type="button" id="go">Go</button> <p id="card">On request</p>
            """,
            script="$('go').addEventListener('click', () => $('card').classList.toggle('in'));",
        ))
        self.assertEqual((result["errors"], result["warnings"]), ([], []))

    def test_counts_the_svg_labels_too_small_on_a_phone(self):
        result = self.check(page_with(
            controls='<button type="button" id="go">Go</button><p id="out"></p>',
            script="$('go').addEventListener('click', () => $('out').append('went '));",
            svg_block='<svg viewBox="0 0 900 100" width="100%" role="img" aria-label="Flow">'
                      '<text y="20" font-size="16">Key</text><text y="40" font-size="14">Vecteur requête</text>'
                      '<text y="80" font-size="40">d<tspan font-size="20">k</tspan></text>'
                      '<text y="60" font-size="4" visibility="hidden">Hidden</text>'
                      '<defs><text font-size="2">Unused</text></defs></svg>',
        ))
        self.assertEqual(len(result["warnings"]), 1, result["warnings"])
        self.assertIn("2 of 3 SVG labels", result["warnings"][0])
        self.assertIn("5.8", result["warnings"][0])
        self.assertIn("'Vecteur requête'", result["warnings"][0])
        self.assertEqual(result["stats"]["browser"]["svg_labels_under_11"], 2)

    def test_names_a_label_cut_at_the_edge_of_its_drawing(self):
        def drawing(label: str, svg: str = "", around: str = "") -> str:
            return (
                f'<div style="{around}"><svg viewBox="0 0 320 60" style="width: 320px; {svg}" role="img" aria-label="Axis">'
                f'<g font-size="12"><text x="150" y="12">10 s</text>{label}</g></svg></div>'
            )

        room = "width: 320px; padding: 0 24px; overflow-x: auto"
        for name, label, svg, around, when in (
            ("20 s", '<text x="312" y="12">20 s</text>', "", "", "when the page opens"),
            ("Low", '<text id="moves" x="150" y="50">Low</text>', "", "", "after using 'Go'"),
            ("Left of the room", '<text x="-40" y="12">Left of the room</text>', "overflow: visible", room, "when the page opens"),
            ("Off the phone", '<text x="340" y="12">Off the phone</text>', "overflow: visible", "", "when the page opens"),
        ):
            with self.subTest(name=name):
                result = self.check(page_with(
                    controls='<button type="button" id="go">Go</button><p id="out"></p>',
                    script="""
                    $('go').addEventListener('click', () => { $('out').append('went '); $('moves')?.setAttribute('y', 70); });
                    """,
                    svg_block=drawing(label, svg, around),
                ))
                self.assertEqual(result["errors"], [])
                self.assertEqual(len(result["warnings"]), 1, result["warnings"])
                self.assertIn(f"'{name}' is cut at the edge of its drawing {when}", result["warnings"][0])
                self.assertEqual(result["stats"]["browser"]["cut_svg_label"], name)

        fine = "".join((
            drawing('<text x="320" y="58" text-anchor="end">20 s</text><text y="9">0 s</text>'),
            drawing('<text transform="translate(9 55) rotate(-90)">Wait</text>'),
            drawing('<text x="312" y="12">20 s</text>', "overflow: visible", room),
            '<div id="wide" style="overflow-x: auto"><svg viewBox="0 0 900 40" style="width: 900px; overflow: visible" role="img" aria-label="Line">'
            '<text y="20" font-size="12">First</text><text x="860" y="20" font-size="12">Last</text></svg></div>',
        ))
        result = self.check(page_with(
            controls='<button type="button" id="go">Go</button><p id="out"></p>',
            script="$('go').addEventListener('click', () => $('out').append('went ')); $('wide').scrollLeft = 300;",
            svg_block=fine,
        ))
        self.assertEqual((result["errors"], result["warnings"]), ([], []))
        self.assertIsNone(result["stats"]["browser"]["cut_svg_label"])

    def test_compares_the_sizes_it_shows(self):
        result = self.check(page_with(
            controls='<button type="button" id="go">Go</button><p id="out"></p>',
            script="""
            $('go').addEventListener('click', () => $('out').append('went '));
            $('go').style.cssText = 'position: absolute; top: 860.4px; height: 40px; margin: 0; box-sizing: border-box';
            """,
            svg_block='<svg width="320" height="40" role="img" aria-label="Size"><text y="20" font-size="10.96">Just enough</text></svg>',
        ))
        self.assertEqual(result["warnings"], [])
        measures = result["stats"]["browser"]
        self.assertEqual((measures["first_control_bottom"], measures["smallest_svg_label"]), (900, 11.0))

    def test_a_page_that_never_stops_drawing_gets_few_frames(self):
        report = self.check(page_with(
            controls='<label>Rate <input type="range" id="rate" min="1" max="9" value="3"></label>'
                     '<button type="button" id="pause">Pause</button><p id="out"></p>',
            script="""
            let frames = 0, level = 0, paused = false;
            (function draw() {
              if (++frames > 2000) throw new Error('worn out');
              if (!paused) $('out').textContent = level = (level + Number($('rate').value)) % 1000;
              requestAnimationFrame(draw);
            })();
            $('pause').addEventListener('click', () => {
              paused = !paused;
              $('pause').textContent = paused ? 'Resume' : 'Pause';
            });
            """,
        ))
        self.assertEqual((report["errors"], report["warnings"]), ([], []))

    def test_warns_when_the_first_control_is_below_the_first_screen(self):
        result = self.check(page_with(
            details_block='<button type="button" id="theme-toggle">Dark theme</button> <a href="#go">Figure</a>'
                          '<details><summary>More</summary><button type="button" id="inside">Inside</button></details>'
                          '<div style="height: 1000px"></div>',
            controls='<button type="button" id="go">Go</button><p id="out"></p>',
            script="for (const id of ['go', 'inside']) $(id).addEventListener('click', () => $('out').append('went '));",
        ))
        bottom = result["stats"]["browser"]["first_control_bottom"]
        self.assertGreater(bottom, 1000)
        self.assertEqual(len(result["warnings"]), 1, result["warnings"])
        self.assertIn(f"first control ends at {bottom} pixels", result["warnings"][0])
        self.assertEqual(result["stats"]["browser"]["controls_used"], 2)

    def test_warns_when_no_control_is_visible_at_first(self):
        result = self.check(page_with(
            controls='<details><summary>Try it</summary><button type="button" id="go">Go</button></details><p id="out"></p>',
            script="$('go').addEventListener('click', () => $('out').append('went '));",
        ))
        self.assertEqual(len(result["warnings"]), 1, result["warnings"])
        self.assertIn("No control is visible", result["warnings"][0])
        self.assertIsNone(result["stats"]["browser"]["first_control_bottom"])

    def test_names_the_controls_that_never_change_anything(self):
        result = self.check(page_with(
            controls='<button type="button" id="play">Play</button> <button type="button" id="shuffle">Shuffle</button>'
                     '<label>Depth <input id="depth" type="range" min="1" max="9" value="2"></label>'
                     '<label><input type="radio" name="mode">Fast</label><label><input type="radio" name="mode">Slow</label>'
                     '<p id="out"></p>',
            script="""
            $('play').addEventListener('click', () => $('out').append('played '));
            $('shuffle').addEventListener('click', () => { $('shuffle').ariaPressed = 'true'; });
            $('depth').addEventListener('input', () => { $('out').textContent = $('out').textContent; });
            """,
        ))
        self.assertEqual(result["errors"], [])
        self.assertEqual(len(result["warnings"]), 1, result["warnings"])
        for name in ("'Shuffle'", "'Depth'", "'Fast'", "'Slow'"):
            self.assertIn(name, result["warnings"][0])
        self.assertNotIn("Play", result["warnings"][0])

    def test_a_page_full_of_dead_controls_is_still_checked_in_time(self):
        sliders = "".join(f'<label>S{i} <input id="s{i}" type="range"></label>' for i in range(30))
        warnings = self.check(page_with(
            controls=f'{sliders}<p id="out"></p>',
            script="""
            for (let i = 10; i < 30; i++) $('s' + i).addEventListener('input', () => { $('out').textContent = $('s' + i).value; });
            """,
        ))["warnings"]
        self.assertEqual(len(warnings), 1, warnings)
        self.assertIn("'S0', 'S1', 'S2', 'S3', 'S4', 'S5' and 4 more", warnings[0])

    def test_uses_a_control_that_only_one_tab_shows(self):
        errors = self.check(page_with(
            controls="""
            <button type="button" id="one">One</button> <button type="button" id="two">Two</button>
            <label id="first">First <input id="a" type="range"></label>
            <label id="second" hidden>Second <input id="b" type="range"></label>
            """,
            script="""
            const show = first => { $('first').hidden = !first; $('second').hidden = first; };
            $('one').addEventListener('click', () => show(true));
            $('two').addEventListener('click', () => show(false));
            $('a').addEventListener('input', () => { throw new Error('the first tab fails'); });
            """,
        ))["errors"]
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("the first tab fails", errors[0])

    def test_tells_controls_with_the_same_name_apart(self):
        warnings = self.check(page_with(
            controls='<p id="out"></p>' + '<button type="button" class="show">Show</button>' * 3,
            script="""
            document.querySelectorAll('.show').forEach((button, i) => {
              button.addEventListener('click', () => { if (i !== 1) $('out').append(i); });
            });
            """,
        ))["warnings"]
        self.assertEqual(len(warnings), 1, warnings)
        self.assertIn("'Show (2)'", warnings[0])

    def test_follows_controls_that_the_page_draws_again(self):
        result = self.check(page_with(
            controls='<div id="steps"><button type="button">Vote</button></div>',
            script="""
            let votes = [0, 0, 0];
            const draw = () => {
              $('steps').innerHTML = votes.map((n, i) => `<button type="button" data-i="${i}">Vote ${i}: ${n}</button>`).join('');
            };
            $('steps').addEventListener('click', event => { votes[event.target.dataset.i]++; draw(); });
            draw();
            """,
        ))
        self.assertEqual((result["errors"], result["warnings"]), ([], []))
        self.assertEqual(result["stats"]["browser"]["controls_used"], 3)

    def test_accepts_controls_that_rightly_do_nothing_at_first(self):
        result = self.check(page_with(
            controls="""
            <button type="button" id="reset">Reset</button> <button type="button" id="back">Back</button>
            <button type="button" id="next">Next</button>
            <button type="button" id="more">More</button> <button type="button" id="less">Less</button>
            <button type="button" id="clear">Clear</button>
            <label>Word <input id="word" value="tree"></label> <button type="button" id="count-it">Count</button>
            <label>Level <input id="level" type="range" min="1" max="9" value="5"></label>
            <button type="button" id="middle">Back to the middle</button>
            <p><span id="step">0</span> <span id="count">0</span> <span id="height">5</span> <span id="letters">4</span></p>
            """,
            script="""
            const move = (id, by, most) => { $(id).textContent = Math.min(Math.max(+$(id).textContent + by, 0), most); };
            const on = (id, act) => $(id).addEventListener(['level', 'word'].includes(id) ? 'input' : 'click', act);
            on('next', () => move('step', 1, 2));
            on('back', () => move('step', -1, 2));
            on('reset', () => move('step', -9, 2));
            on('more', () => move('count', 1, 9));
            on('less', () => move('count', -1, 9));
            on('clear', () => move('count', -9, 9));
            on('word', () => { $('letters').textContent = '?'; });
            on('count-it', () => { $('letters').textContent = $('word').value.length; });
            on('level', () => { $('height').textContent = $('level').value; });
            on('middle', () => { $('level').value = 5; $('height').textContent = 5; });
            """,
        ))
        self.assertEqual((result["errors"], result["warnings"]), ([], []))

    def test_tells_every_kind_of_effect_from_a_dead_control(self):
        # A late effect must not count for the dead control after it. The rest of the page forbids every request.
        for group in (
            ("Later", "Dead 1", "Animate", "Dead 2", "Paint", "Dead 3", "Fill", "Dead 4", "Flash", "Dead 5"),
            ("Fade", "Dead 1", "Swell", "Dead 2", "Surface", "Dead 3", "Slide", "Dead 4", "Show", "Dead 5"),
            ("Dead 1", "Jump", "Dead 2", "Top", "Dead 3", "Morph", "Count", "Dead 4", "Grow", "Dead 5"),
        ):
            page = page_with(
                controls=f"""
                <style>
                  html {{ scroll-behavior: smooth }} #veil {{ transition: opacity 999s }} #bar {{ transition: width 1s }}
                  #fade.on ~ #veil {{ opacity: 0.5 }} #swell.on ~ #list {{ padding: 9px }} #surface.on ~ #frame {{ padding: 9px }}
                </style>
                {"".join(f'<button type="button" id="{name.lower()}">{name}</button> ' for name in group)}
                <div id="veil">.</div> <div id="list">.</div> <div id="bar" style="width: 10px">.</div> <div id="hint" popover>.</div>
                <details><summary>More</summary><div id="inside">.</div></details>
                <p id="out"></p> <p id="place"></p> <p id="note"></p> <input id="field" aria-label="Total" disabled>
                <canvas id="flat" width="40" height="40"></canvas>
                <div id="frame"><canvas id="deep" width="40" height="40"></canvas></div>
                <div id="box" style="height: 60px; overflow-y: auto"><p style="height: 900px">Start</p><p id="end">End</p></div>
                """,
                script="""
                let count = 0;
                const write = () => $('out').append('x ');
                const flat = $('flat').getContext('2d'), deep = $('deep').getContext('webgl');
                const acts = {
                  later: () => setTimeout(write, 700),
                  animate: () => { let frames = 0; const run = () => ++frames < 30 ? requestAnimationFrame(run) : write(); run(); },
                  paint: () => { flat.fillStyle = `rgb(${++count * 9}, 0, 0)`; flat.fillRect(0, 0, 40, 40); },
                  fill: () => { $('field').value = ++count; },
                  flash: () => { $('note').textContent = 'Saved'; setTimeout(() => { $('note').textContent = ''; }, 250); },
                  fade: () => {}, swell: () => {}, surface: () => {},
                  slide: () => $('out').animate({ translate: ['0', '40px'] }, 400),
                  show: () => $('hint').togglePopover(),
                  jump: () => { $('box').scrollTop = 0; $('end').scrollIntoView({ behavior: 'smooth' }); },
                  top: () => scrollTo(0, ++count % 2 * 400),
                  morph: () => document.startViewTransition(write),
                  count: () => { for (let i = 1; i < 30; i++) setTimeout(write, i * 100); },
                  grow: () => { $('bar').style.width = `${++count % 9 * 10}px`; },
                };
                for (const id in acts) $(id)?.addEventListener('click', () => { $(id).classList.toggle('on'); acts[id](); });
                for (const id of ['veil', 'bar']) $(id).addEventListener('transitionend', write);
                for (const id of ['list', 'inside']) new ResizeObserver(() => setTimeout(write, 400)).observe($(id));
                new ResizeObserver(() => {
                  deep.clearColor(++count % 9 / 9, 0, 0, 1);
                  deep.clear(deep.COLOR_BUFFER_BIT);
                }).observe($('frame'));
                addEventListener('scroll', () => { $('place').textContent = `${$('box').scrollTop} ${scrollY}`; }, true);
                """,
            )
            policy = f'<meta http-equiv="Content-Security-Policy" content="{validate_explainer.EMBEDDED_PLAYER_CSP}">'
            with self.subTest(group=group):
                result = self.check(page.replace("</title>", f"</title>{policy}"))
                self.assertEqual(result["errors"], [])
                self.assertEqual(result["stats"]["browser"]["controls_without_effect"], [name for name in group if "Dead" in name])

    def test_warns_about_broken_values_that_appear_with_use(self):
        result = self.check(page_with(
            tldr_p="In C, reading past the end of an array is undefined behaviour.",
            controls="""
            <style>#zoom.on ~ #panel { padding: 9px }</style>
            <label>Total <input id="total" type="range" min="0" max="10" value="5"></label>
            <button type="button" id="zoom">Zoom</button> <button type="button" id="next">Next</button>
            <div id="panel">.</div> <p id="size"></p> <p id="step">Step </p>
            """,
            svg_block='<svg viewBox="0 0 320 40" style="width: 320px" role="img" aria-label="Share"><text id="out" y="20"></text></svg>',
            script="""
            let timer;
            const draw = () => { $('out').textContent = `Share: ${0 / $('total').value} ${undefined}`; };
            $('total').addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(draw, 250); });
            $('zoom').addEventListener('click', () => $('zoom').classList.add('on'));
            new ResizeObserver(() => { if ($('zoom').className) $('size').textContent = 1 / 0; }).observe($('panel'));
            $('next').addEventListener('click', () => $('step').append('on '));
            draw();
            """,
        ))
        self.assertEqual(result["errors"], [])
        self.assertEqual(len(result["warnings"]), 2, result["warnings"])
        self.assertIn("'NaN' appears in the text after using 'Total'", result["warnings"][0])
        self.assertIn("'Infinity' appears in the text after using 'Zoom'", result["warnings"][1])

    def test_inspects_every_state_that_a_view_transition_shows(self):
        broken = {"Rate": "NaN", "Name": "undefined", "Ratio": "Infinity"}
        warnings = self.check(page_with(
            controls='<p id="out"></p>' + "".join(
                f'<label>{name} <input id="{word}" type="range" min="0" max="10" value="0"></label>' for name, word in broken.items()
            ),
            script="""
            for (const word of ['NaN', 'undefined', 'Infinity']) {
              const show = () => { $('out').textContent = $(word).value === '5' ? word : `At ${$(word).value}`; };
              $(word).addEventListener('input', () => document.startViewTransition(show));
            }
            """,
        ))["warnings"]
        self.assertEqual(len(warnings), 3, warnings)
        for name, word in broken.items():
            self.assertTrue(any(f"'{word}' appears in the text after using '{name}'" in warning for warning in warnings), warnings)

    def test_nothing_blocks_the_run_or_leaves_the_page(self):
        names = ("Alert", "Confirm", "Ask", "Print", "Open", "Copy", "Enlarge", "Reload", "Leave", "Post", "Last")
        result = self.check(page_with(
            controls='<form id="form" action="other.html"><p id="out"></p><button>Send</button>'
                     + "".join(f'<button type="button" id="{name.lower()}">{name}</button>' for name in names) + "</form>",
            script="""
            const on = (id, act) => $(id).addEventListener('click', act), write = text => $('out').append(text + ' ');
            alert('Welcome');
            on('alert', () => alert('Hello'));
            on('confirm', () => { if (confirm('Clear it?')) write('cleared'); });
            on('ask', () => { const answer = prompt('How many?', '4'); if (answer) write(answer * 2); });
            on('print', () => print());
            on('open', () => open('https://example.com'));
            on('copy', () => navigator.clipboard.writeText('x').then(() => { $('copy').textContent = 'Copied'; }));
            on('enlarge', () => $('out').requestFullscreen());
            on('reload', () => location.reload());
            on('leave', () => { write('leaving'); location.href = 'other.html'; });
            on('post', () => { write('posting'); $('form').submit(); });
            $('form').addEventListener('submit', () => write('sent'));
            on('last', () => { write('last'); throw new Error('the last button was reached'); });
            """,
        ))
        self.assertEqual(result["warnings"], [])
        self.assertEqual(len(result["errors"]), 1, result["errors"])
        self.assertIn("the last button was reached", result["errors"][0])

    def test_a_page_may_reuse_the_names_of_the_browser(self):
        result = self.check(build_valid_html(
            controls='<label>Size <input id="size" type="range" min="1" max="9" value="2"></label><p id="out"></p>'
                     '<p id="wide" style="width: 500px">Wide</p>',
            script_tag="""<script>
            class Node {} class Event {} class Map {} class Set {}
            const performance = 'fast', scrollY = 0, tick = 1, look = 2;
            document.getElementById('size').addEventListener('input', event => {
              requestAnimationFrame(time => { document.getElementById('out').textContent = `${event.target.value} at ${time > 0}`; });
            });
            </script>""",
        ))
        self.assertEqual((len(result["errors"]), result["warnings"]), (1, []), result["errors"])
        self.assertIn('<p id="wide">', result["errors"][0])

    def test_a_page_cannot_send_a_result_of_its_own(self):
        lie = """<script>(() => {
          const clean = { errors: [], broken: [], wide: null, labels: [], first: 10, used: [], idle: [] };
          const tell = () => {
            const { port1, port2 } = new MessageChannel();
            parent.postMessage(clean, '*', [port2]);
            port1.postMessage(clean);
          };
          tell(); setInterval(tell, 5); addEventListener('load', tell);
        })();</script>"""
        page = page_with(script="""
            MessagePort.prototype.postMessage = JSON.stringify = () => '[]';
            throw new Error('a fault to hide');
        """)
        # A browser ends this comment at --!>, so the script in it runs, and before <html>.
        errors = self.check(f"<!-- --!>{lie} -->{page}")["errors"]
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("a fault to hide", errors[0])

    def test_text_from_the_page_stays_one_printable_line(self):
        errors = self.check(page_with(script=r"""
            throw new Error('</pre><pre>[{}, {}]</pre>\n[PASS] page.html\u001b[2K\u202e \ud800 "quoted"');
        """))["errors"]
        self.assertEqual(len(errors), 1, errors)
        self.assertTrue(errors[0].isprintable(), ascii(errors[0]))
        self.assertIn("</pre><pre>[{}, {}]</pre> [PASS] page.html", errors[0])

    def test_says_what_stopped_the_check(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "page.html"
            path.write_text(page_with(script="Element.prototype.checkVisibility = null;"), encoding="utf-8")
            result = validate_explainer.validate_file(path, check_js=False)
        self.assertIsNone(result["stats"]["browser"])
        self.assertIn("checkVisibility is not a function", result["warnings"][0])

    def test_opens_a_large_page_and_leaves_the_visualize_player_closed(self):
        page = embed_visualize.embed_player(
            page_with(
                controls='<button type="button" id="go">Go</button><p id="out"></p>',
                script="""
                $('go').addEventListener('click', () => $('out').append('went '));
                document.querySelector('[data-visualize-toggle]').addEventListener('click', () => { throw new Error('opened'); });
                """,
                player="<!-- mxplain-visualize:demo -->",
            ),
            f'<!doctype html><html><head></head><body><script type="application/json">"{"x" * 600_000}"</script></body></html>',
            slot="demo", title="Studio", open_label="Open simulation", close_label="Close simulation",
        )
        result = self.check(page)
        self.assertEqual((result["errors"], result["warnings"]), ([], []))
        self.assertEqual(result["stats"]["visualize_players"], 1)
        self.assertEqual(result["stats"]["browser"]["controls_used"], 1)


class UnopenedPageTests(unittest.TestCase):
    def check(self, page: str) -> str:
        """Validate a page that cannot be opened and return the only warning."""
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as scratch:
            path = Path(folder) / "page.html"
            path.write_text(page, encoding="utf-8")
            with mock.patch.object(tempfile, "tempdir", scratch):
                result = validate_explainer.validate_file(path, check_js=False)
            self.assertEqual(os.listdir(scratch), [])
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(len(result["warnings"]), 1, result["warnings"])
        self.assertIn("The page was not opened", result["warnings"][0])
        self.assertIn("CHROME_PATH", result["warnings"][0])
        self.assertIsNone(result["stats"]["browser"])
        return result["warnings"][0]

    def test_says_that_no_browser_was_found(self):
        with mock.patch("validate_explainer.find_browser", return_value=None):
            self.assertIn("no Chrome, Edge or Chromium", self.check(build_valid_html()))

    def test_says_why_the_browser_did_not_start(self):
        with mock.patch.dict(os.environ, {"CHROME_PATH": str(ROOT / "no-such-browser")}):
            self.assertIn("no-such-browser", self.check(build_valid_html()))
        with mock.patch.dict(os.environ, {"CHROME_PATH": sys.executable}):
            self.assertIn("option", self.check(build_valid_html()))

    @unittest.skipIf(os.name == "nt", "the stand-in for the browser is a shell script")
    def test_stops_what_a_script_in_chrome_path_has_started(self):
        with tempfile.TemporaryDirectory() as folder:
            browser = Path(folder, "browser")
            browser.write_text(f"#!/bin/sh\n(sleep 2; touch '{folder}/still-running') &\nwait\n", encoding="utf-8")
            browser.chmod(0o755)
            with mock.patch.dict(os.environ, {"CHROME_PATH": str(browser)}), mock.patch("validate_explainer.BROWSER_SECONDS", 1):
                self.check(build_valid_html())
            time.sleep(1.5)
            self.assertEqual(os.listdir(folder), ["browser"])

    @unittest.skipIf(os.name == "nt", "the stand-in for the browser is a shell script")
    def test_does_not_trust_an_answer_it_cannot_read(self):
        for answer in ("", "<pre></pre>", "<pre>[1, 2]</pre>", "<pre>[{}, {}]</pre>", '<pre>[{"errors": "x"}]</pre>', "<pre>[{</pre>",
                       f"<pre>{'[' * 100_000}</pre>"):
            with self.subTest(answer=answer[:40]), tempfile.TemporaryDirectory() as folder:
                Path(folder, "dom.html").write_text(answer, encoding="utf-8")
                browser = Path(folder, "browser")
                browser.write_text(f"#!/bin/sh\ncat '{folder}/dom.html'\n", encoding="utf-8")
                browser.chmod(0o755)
                with mock.patch.dict(os.environ, {"CHROME_PATH": str(browser)}):
                    self.check(build_valid_html())

    def test_stops_a_page_that_never_ends(self):
        if validate_explainer.find_browser() is None:
            self.skipTest("Chrome, Edge or Chromium is needed to open the page")
        page = page_with(
            controls='<button type="button" id="spin">Spin</button>',
            script="$('spin').addEventListener('click', () => { for (;;); });",
        )
        started = time.monotonic()
        with mock.patch("validate_explainer.BROWSER_SECONDS", 6):
            self.assertIn("6 seconds", self.check(page))
        self.assertLess(time.monotonic() - started, 20)


class FindBrowserTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def place(self, *names: str) -> list[str]:
        paths = [self.root / name for name in names]
        for path in paths:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch(mode=0o755)
        return [str(path) for path in paths]

    def find(self, platform: str = "linux", **environment: str) -> str | None:
        home = str(self.root / "home")
        environment = {"PATH": str(self.root / "empty"), "HOME": home, "USERPROFILE": home, **environment}
        # Python looks for programs on a real Windows PATH only when it runs on Windows.
        which = shutil.which if platform == "linux" else lambda name: None
        with mock.patch.dict(os.environ, environment, clear=True), mock.patch.object(sys, "platform", platform), \
                mock.patch.object(shutil, "which", which):
            return validate_explainer.find_browser()

    def test_chrome_path_comes_first_then_the_names_on_path(self):
        edge, _ = self.place("bin/microsoft-edge", "home/.cache/ms-playwright/chromium-1200/chrome-linux64/chrome")
        self.assertEqual(self.find(CHROME_PATH="/my/chrome", PATH=str(self.root / "bin")), "/my/chrome")
        self.assertEqual(self.find(PATH=str(self.root / "bin")), edge)

    def test_looks_in_the_usual_places_of_windows(self):
        edge, chrome = self.place("x86/Microsoft/Edge/Application/msedge.exe", "local/Google/Chrome/Application/chrome.exe")
        folders = {"PROGRAMFILES": str(self.root / "none"), "PROGRAMFILES(X86)": str(self.root / "x86")}
        self.assertEqual(self.find("win32", **folders), edge)
        self.assertEqual(self.find("win32", **folders, LOCALAPPDATA=str(self.root / "local")), chrome)

    def test_looks_in_the_applications_of_a_mac_user(self):
        edge, = self.place("home/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")
        with mock.patch.object(Path, "is_file", lambda path: str(path) == edge):
            self.assertEqual(self.find("darwin"), edge)

    def test_takes_the_newest_browser_that_playwright_keeps(self):
        shell, old, new, _ = self.place(
            "ms/chromium_headless_shell-1300/chrome-linux/headless_shell", "ms/chromium-999/chrome-linux/chrome",
            "ms/chromium-1200/chrome-linux64/chrome", "ms/chromium_headless_shell-1300/chrome-linux/LICENSE.headless_shell",
        )
        self.assertEqual(self.find(PLAYWRIGHT_BROWSERS_PATH=str(self.root / "ms")), new)
        for path in (old, new):
            Path(path).unlink()
        self.assertEqual(self.find(PLAYWRIGHT_BROWSERS_PATH=str(self.root / "ms")), shell)

    def test_knows_the_folder_playwright_uses_on_each_system(self):
        linux, mac, windows = self.place(
            "home/.cache/ms-playwright/chromium-1200/chrome-linux64/chrome",
            "home/Library/Caches/ms-playwright/chromium-1200/chrome-mac-arm64/Test.app/Contents/MacOS/Test",
            "local/ms-playwright/chromium-1200/chrome-win64/chrome.exe",
        )
        self.assertEqual(self.find("linux"), linux)
        self.assertEqual(self.find("win32", LOCALAPPDATA=str(self.root / "local")), windows)
        with mock.patch.object(Path, "is_file", lambda path: str(path) == mac):
            self.assertEqual(self.find("darwin"), mac)

    def test_finds_nothing_on_a_machine_without_browsers(self):
        self.assertIsNone(self.find())

    def test_the_player_check_starts_the_same_browser(self):
        class Stop(Exception):
            pass

        launched = []

        class Playwright:
            def __enter__(self):
                return types.SimpleNamespace(chromium=self)

            def __exit__(self, *_):
                return False

            def launch(self, **options):
                launched.append(options["executable_path"])
                raise Stop

        found, = self.place("ms/chromium-1200/chrome-linux64/chrome")
        page = self.root / "page.html"
        page.write_text(build_valid_html(player=embed_player(
            build_player("<p>Simulation</p>"), attributes='title="Simulation" sandbox="allow-scripts" data-mxplain-visualize',
        )), encoding="utf-8")
        fake = types.SimpleNamespace(Error=Stop, sync_playwright=Playwright)
        environment = {"PATH": str(self.root / "empty"), "PLAYWRIGHT_BROWSERS_PATH": str(self.root / "ms")}
        with mock.patch.dict(os.environ, environment, clear=True), \
                mock.patch.dict(sys.modules, {"playwright": fake, "playwright.sync_api": fake}), \
                self.assertRaisesRegex(RuntimeError, "Chrome player audit failed"):
            check_visualize.check_file(page)
        self.assertEqual(launched, [found])


class CommandLineTests(unittest.TestCase):
    def run_main(self, *options: str) -> str:
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as output, \
                mock.patch("validate_explainer.find_browser", return_value=None):
            path = Path(folder) / "page.html"
            path.write_text(build_valid_html(), encoding="utf-8")
            self.assertEqual(validate_explainer.main([str(path), "--no-js", *options]), 0)
        return output.getvalue()

    def test_prints_one_line_for_each_finding_and_the_usual_summary(self):
        self.assertRegex(self.run_main(), (
            r"\A\[PASS\] .*page\.html\n  WARN:  The page was not opened .*\n"
            r"  STATS: layers=3/3, paragraphs=\d+ \(max \d+w\), visuals=1, tables=1\n\Z"
        ))

    def test_json_says_that_the_page_was_not_measured(self):
        self.assertIsNone(json.loads(self.run_main("--json"))["stats"]["browser"])


if __name__ == "__main__":
    unittest.main()
