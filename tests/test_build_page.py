import codecs
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "mxplain" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import build_page

CONTENT = """<title>Perché serve un pool</title>
<main lang="it" data-skip-label="Vai al testo" data-nav-label="Sezioni" data-theme-label="Tema scuro">
<header>
  <p>Concetto, dal manuale di PostgreSQL</p>
  <h1>Perché serve un pool</h1>
  <p>Quanto costa aprire una connessione</p>
</header>
<section id="breve" data-layer="tldr" data-nav="In breve">
  <h2>Il pool paga ogni connessione una volta sola</h2>
  <p class="core-box">Un pool tiene aperte alcune connessioni. Serve perché aprirne una costa tempo.</p>
  <figure class="figure-panel">
    <figcaption class="figure-header"><h3 class="figure-title">Richieste e connessioni</h3></figcaption>
    <div class="figure-body">
      <div class="controls-row">
        <label>Richieste: <span id="pool-n">3</span> <input id="pool-r" type="range" min="1" max="9" value="3"></label>
      </div>
      <div class="svg-wrap" tabindex="0" role="region" aria-label="Richieste">
        <svg viewBox="0 0 320 40" role="img" aria-labelledby="pool-t">
          <title id="pool-t">Richieste servite</title><rect id="pool-b" width="90" height="20"/>
        </svg>
      </div>
    </div>
  </figure>
  <dl class="context-strip" data-mxplain="context">
    <div class="context-tile"><dt>Dove si incontra</dt><dd>In ogni servizio web con un database.</dd></div>
  </dl>
  <details><summary>Cos'è una connessione?</summary><div class="details-body"><p>Un canale aperto.</p></div></details>
</section>
<section id="esempio" data-layer="analogy" data-nav="Esempio">
  <h2>Tre richieste usano una connessione</h2>
  <p>La prima richiesta apre la connessione, le altre due la trovano pronta.</p>
</section>
<section id="come" data-layer="mechanism" data-nav="Come funziona">
  <h2>Il server crea un processo per ogni connessione</h2>
  <div class="table-wrap"><table><tr><th scope="col">Caso</th><th scope="col">Processi</th></tr></table></div>
</section>
<footer data-mxplain="verification" data-audit="pending"><h2>Fonti</h2><p>Non ancora controllato.</p></footer>
</main>
<script>
(function () {
  const range = document.getElementById('pool-r');
  range.addEventListener('input', () => {
    document.getElementById('pool-n').textContent = range.value;
    document.getElementById('pool-b').setAttribute('width', range.value * 30);
  });
})();
</script>
"""


class PageWords(HTMLParser):
    """The words of the shell as a reader gets them: attributes and text, decoded."""

    def __init__(self, page: str) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self.nav_label = ""
        self.lang = ""
        self.title = ""
        self._text = ""
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        self._text = ""
        values = dict(attrs)
        if tag == "html":
            self.lang = values["lang"]
        elif tag == "nav":
            self.nav_label = values["aria-label"]
        elif tag == "a" and values["href"].startswith("#"):
            self.links.append((values["href"], ""))

    def handle_data(self, data):
        self._text += data

    def handle_endtag(self, tag):
        if tag == "title" and not self.title:
            self.title = self._text
        elif tag == "a":
            self.links[-1] = (self.links[-1][0], self._text)


class BuildPageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "pool.html"
        patcher = mock.patch.object(build_page.validate_explainer, "main", return_value=0)
        self.validate = patcher.start()
        self.addCleanup(patcher.stop)

    def build(self, content):
        """Run the command on this content: exit code, printed lines, bytes left on disk."""
        self.path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        printed = io.StringIO()
        with redirect_stderr(printed):
            code = build_page.main([str(self.path)])
        self.assertEqual(os.listdir(self.path.parent), [self.path.name], "a temporary file was left behind")
        return code, printed.getvalue().splitlines(), self.path.read_bytes()

    def page(self, content):
        code, lines, data = self.build(content)
        self.assertEqual((code, lines), (0, []))
        return data.decode("utf-8")

    def test_content_gets_the_shell_around_it(self):
        page = self.page(CONTENT)
        words = PageWords(page)
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertTrue(page.rstrip().endswith("</html>"))
        self.assertEqual(words.lang, "it")
        self.assertEqual(words.title, "Perché serve un pool")
        self.assertEqual(words.nav_label, "Sezioni")
        self.assertIn("Tema scuro</button>", page)
        skip, *sections = words.links
        self.assertEqual(skip[1], "Vai al testo")
        self.assertEqual(sections, [("#breve", "In breve"), ("#esempio", "Esempio"), ("#come", "Come funziona")])
        self.assertIn(f'id="{skip[0][1:]}"', page)
        inside_main = CONTENT.split('data-theme-label="Tema scuro">')[1]
        self.assertIn(inside_main, page)
        self.assertEqual(page.count("<title>"), 1)

    def test_the_validator_has_the_last_word(self):
        self.validate.return_value = 7
        code, _, _ = self.build(CONTENT)
        self.assertEqual(code, 7)
        self.validate.assert_called_once_with([str(self.path)])

    def test_a_complete_page_is_only_validated(self):
        built = self.page(CONTENT).encode("utf-8")
        for page in (
            built,
            b"<!doctype html>\r\n<title>Mine</title>",
            b"\n<HTML lang=en><title>Mine</title>",
            b"<!-- saved --> <!-- twice -->\n<!DOCTYPE html><title>Mine</title>",
            codecs.BOM_UTF8 + b"<!DOCTYPE html><title>Mine</title>",
        ):
            with self.subTest(page=page[:40]):
                self.validate.reset_mock()
                code, lines, after = self.build(page)
                self.assertEqual((code, lines, after), (0, [], page))
                self.validate.assert_called_once()

    def test_a_page_quoted_in_the_content_does_not_make_it_complete(self):
        page = self.page(CONTENT + "<script>const sample = '<!DOCTYPE html><html></html>';</script>\n")
        self.assertEqual(page.count("<head>"), 1)

    def test_unusable_content_is_not_written_and_each_problem_takes_one_line(self):
        cases = (
            ("no title", "<title>Perché serve un pool</title>", "", ["<title>"]),
            ("empty title", "Perché serve un pool</title>", " </title>", ["<title>"]),
            ("no language", ' lang="it"', "", ["lang="]),
            ("no skip label", ' data-skip-label="Vai al testo"', "", ["data-skip-label="]),
            ("no navigation label", ' data-nav-label="Sezioni"', "", ["data-nav-label="]),
            ("empty theme label", '"Tema scuro"', '" "', ["data-theme-label="]),
            ("section without id", ' id="esempio"', "", ['id="', "analogy"]),
            ("section without name", ' data-nav="Come funziona"', "", ["data-nav=", "mechanism"]),
            ("missing layer", ' data-layer="tldr"', "", ["<section", 'data-layer="tldr"']),
        )
        for name, old, new, words in cases:
            with self.subTest(name):
                self.assertIn(old, CONTENT)
                content = CONTENT.replace(old, new, 1).encode("utf-8")
                code, lines, after = self.build(content)
                self.assertEqual((code, len(lines)), (2, 1), lines)
                for word in words:
                    self.assertIn(word, lines[0])
                self.assertEqual(after, content)

        code, lines, after = self.build("<p>Solo testo</p>")
        self.assertEqual((code, after), (2, b"<p>Solo testo</p>"))
        self.assertIn("<title>", lines[0])
        self.assertIn('<main lang="..." data-skip-label="..." data-nav-label="..." data-theme-label="...">', lines[1])
        self.validate.assert_not_called()

    def test_words_are_escaped_where_the_shell_prints_them(self):
        odd = """a "b" 'c' <i>&amp;</i>"""
        attribute = odd.replace("&", "&amp;").replace('"', "&quot;")
        content = (
            CONTENT.replace("<title>Perché serve un pool", "<title>&lt;details&gt; &amp;amp; <b>")
            .replace('lang="it"', 'lang="i&quot;t"')
            .replace("Vai al testo", attribute)
            .replace("Sezioni", attribute)
            .replace("Tema scuro", attribute)
            .replace("In breve", attribute)
            .replace('id="breve"', 'id="a&quot;b"')
        )
        page = self.page(content)
        words = PageWords(page)
        self.assertIn("<title>&lt;details&gt; &amp;amp; &lt;b&gt;</title>", page)
        self.assertEqual(words.lang, 'i"t')
        self.assertEqual(words.nav_label, odd)
        self.assertEqual(words.links[0][1], odd)
        self.assertEqual(words.links[1], ('#a"b', odd))
        self.assertIn("a &quot;b&quot; &#x27;c&#x27; &lt;i&gt;&amp;amp;&lt;/i&gt;</button>", page)

    def test_markers_of_the_shell_are_plain_words_in_the_content(self):
        markers = set(re.findall(r"\{\{\w+\}\}", (SCRIPTS / "shell.html").read_text(encoding="utf-8")))
        self.assertGreater(len(markers), 5)
        content = CONTENT
        for word in ("Perché serve un pool", "Vai al testo", "Sezioni", "Tema scuro", "In breve", "Un canale aperto."):
            content = content.replace(word, "MARKER")
        expected = self.page(content)
        for marker in markers | {r"\1"}:
            with self.subTest(marker):
                self.assertEqual(self.page(content.replace("MARKER", marker)), expected.replace("MARKER", marker))

    def test_line_endings_byte_order_mark_and_languages_survive(self):
        words = "Perché 😀 日本語 العربية Ελλάδα"
        content = CONTENT.replace("Un canale aperto.", words).replace("In breve", words)
        inside_main = content.split('data-theme-label="Tema scuro">')[1]

        plain = self.page(content)
        self.assertIn(inside_main, plain)
        self.assertNotIn("\r", plain)

        windows = codecs.BOM_UTF8 + content.replace("\n", "\r\n").encode("utf-8")
        code, _, data = self.build(windows)
        self.assertEqual(code, 0)
        self.assertTrue(data.startswith(codecs.BOM_UTF8 + b"<!DOCTYPE html>\r\n"))
        self.assertEqual(data.count(codecs.BOM_UTF8), 1)
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        self.assertEqual(data.count(b"\r"), data.count(b"\r\n"))
        self.assertEqual(data[len(codecs.BOM_UTF8):].decode("utf-8").replace("\r\n", "\n"), plain)

    def test_a_failed_write_keeps_the_content(self):
        for step in ("os.replace", "shutil.copymode"):
            with self.subTest(step), mock.patch(step, side_effect=PermissionError("in use")) as failed:
                code, lines, after = self.build(CONTENT)
                # A rename is one step only inside the same folder.
                self.assertEqual({Path(name).parent for name in failed.call_args.args}, {self.path.parent})
            self.assertEqual((code, after), (2, CONTENT.encode("utf-8")))
            self.assertEqual(len(lines), 1)
            self.assertIn("in use", lines[0])
        self.validate.assert_not_called()

    @unittest.skipIf(os.name == "nt", "Windows has no permission bits to keep")
    def test_the_page_keeps_the_permissions_of_the_content(self):
        self.path.write_text(CONTENT, encoding="utf-8")
        for mode in (0o600, 0o644):
            with self.subTest(oct(mode)):
                self.path.chmod(mode)
                self.page(CONTENT)
                self.assertEqual(self.path.stat().st_mode & 0o777, mode)

    def test_a_file_that_cannot_be_read_is_explained(self):
        content = CONTENT.encode("utf-16")
        code, lines, after = self.build(content)
        self.assertEqual((code, after), (2, content))
        self.assertEqual(len(lines), 1)
        self.assertIn("UTF-8", lines[0])

        printed = io.StringIO()
        with redirect_stderr(printed):
            code = build_page.main([str(self.path.with_name("absent.html"))])
        self.assertEqual(code, 2)
        self.assertIn("absent.html", printed.getvalue())
        self.validate.assert_not_called()


class CommandLineTests(unittest.TestCase):
    def test_a_built_page_passes_the_real_validator_from_any_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "perché un pool.html"
            path.write_text(CONTENT, encoding="utf-8")
            for run in ("built", "already complete"):
                with self.subTest(run):
                    result = subprocess.run(
                        [sys.executable, "-B", str(SCRIPTS / "build_page.py"), path.name],
                        cwd=folder, capture_output=True, encoding="utf-8", check=False,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn("PASS", result.stdout)
                    self.assertTrue(path.read_text(encoding="utf-8").startswith("<!DOCTYPE html>"))

    @unittest.skipUnless(build_page.validate_explainer.find_browser(), "needs Chrome, Edge or Chromium")
    def test_the_shell_serves_the_scripts_of_a_page(self):
        # The page checks itself: a script error fails the validator.
        script = """
        const drawn = document.getElementById('pool-b').ownerSVGElement;
        if (drawn.style.maxWidth !== '448px') throw new Error('drawing measured before it has its size');
        if (getComputedStyle(document.querySelector('#again th')).textAlign !== 'start') throw new Error('header not above its values');
        for (const part of [drawn, document.querySelector('.controls-row')]) {
          part.toggleAttribute('hidden', true);
          if (part.getClientRects().length) throw new Error('hidden, and still there');
          part.toggleAttribute('hidden', false);
        }
        document.getElementById('pool-r').addEventListener('input', event => {
          document.getElementById('again').innerHTML =
            `<svg viewBox="0 0 300 40" role="img" aria-label="n"><text y="20">${event.target.value}</text></svg>`;
          setTimeout(() => {
            const drawing = document.querySelector('#again svg').style, pen = document.createElement('canvas').getContext('2d');
            if (drawing.minWidth !== '300px' || drawing.maxWidth !== '420px') throw new Error('drawing without its size');
            pen.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--accent');
            if (pen.fillStyle === '#000000') throw new Error('no colour for a canvas');
          });
        });
        """
        content = CONTENT.replace("</script>", script + "</script>").replace("</main>", '<div class="svg-wrap" id="again"><table><tr><th scope="col">n</th></tr></table></div></main>')
        for name, page in ("left to right", content), ("right to left", content.replace('lang="it"', 'lang="ar" dir="rtl"')):
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "page.html"
                path.write_text(page, encoding="utf-8")
                with redirect_stdout(io.StringIO()) as printed:
                    code = build_page.main([str(path)])
                self.assertEqual(code, 0, printed.getvalue())


if __name__ == "__main__":
    unittest.main()
