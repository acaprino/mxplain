# The page file

Write only the content. One command puts the shell around it in the same file: head, styles, navigation, theme button, reading progress and print layout.

## Content

Save it as UTF-8 with its final name. It starts with `<title>`, then `<main>`, then your scripts. Leave out doctype, `<html>`, `<head>` and `<body>`.

```html
<title>Why a connection pool is fast</title>
<main lang="en" data-skip-label="Skip to the text" data-nav-label="Sections" data-theme-label="Dark theme">
<header>
  <p>Concept, from the PostgreSQL manual</p> <!-- kind of source: bug fix, paper, module... -->
  <h1>Why a connection pool is fast</h1>
  <p>What opening a connection costs</p>
</header>
<section id="short" data-layer="tldr" data-nav="In short">
  <h2>...</h2>
  <p class="core-box">...</p>
  <!-- the main figure: figures.md has its markup -->
  <dl class="context-strip" data-mxplain="context">
    <div class="context-tile"><dt>Where you meet it</dt><dd>...</dd></div>
  </dl>
  <details><summary>...</summary><div class="details-body"><p>...</p></div></details>
</section>
<section id="example" data-layer="analogy" data-nav="Example">
  <h2>...</h2>
  <p>...</p>
  <div class="two-col"> <!-- only with an analogy -->
    <div class="card"><span class="badge badge-analogy">Analogy</span><h3>...</h3><p>...</p></div>
    <div class="callout-limit"><span class="badge badge-limit">Limit</span><h3>...</h3><p>...</p></div>
  </div>
</section>
<section id="mechanism" data-layer="mechanism" data-nav="Mechanism">
  <h2>...</h2>
  <ol class="steps"><li><h3>...</h3><p>...</p></li></ol>
  <pre><code>...</code></pre> <!-- only to quote code -->
  <div class="table-wrap"><table>
    <tr><th scope="col">...</th><th scope="col" class="num">...</th></tr>
    <tr><th scope="row">...</th><td class="num">...</td></tr>
  </table></div>
</section>
<footer data-mxplain="verification" data-audit="pending">
  <h2>Sources and check</h2>
  <p>Not checked yet.</p>
  <ul><li>...</li></ul>
</footer>
</main>
<script>/* one function for each figure */</script>
```

- The labels on `<main>` are words of the page: write them in its language. A language written from right to left also needs `dir="rtl"` there.
- Keep `data-nav` to one or two short words. On a phone the three names share one row.
- Do not write section numbers, step numbers or the sign of a disclosure: the shell adds them. A second group of steps continues with `<ol class="steps" start="4">`.
- A figure can have its own `<style>` inside `<main>`. Start each selector with the id of the figure. These rules win over the shell.

## What a figure can use

Classes: `figure-panel`, `figure-header`, `figure-title`, `figure-body` for the frame; `controls-row` for labels, fields and buttons; `btn`; `svg-wrap`, which centres a drawing and enlarges it up to 1.4 times; `tabular` for values that change; `badge` with `badge-verified`, `badge-analogy`, `badge-computed` or `badge-limit`.

| Colour variables | For |
|---|---|
| `--ink`, `--ink-secondary`, `--ink-muted` | text, from strong to faint |
| `--surface`, `--surface-subtle` | backgrounds |
| `--border-strong`, `--border` | lines with a meaning, lines that only separate |
| `--accent`, `--on-accent` | full colour, text on it |
| `--accent-soft`, `--accent-ink` | pale colour, text on it |
| `--badge-limit-bg`, `-ink`, `-border` | pale colour, text and line; also with `verified`, `analogy`, `computed` |

## Build

```bash
python scripts/build_page.py <file.html>
```

- **Exit code 2:** nothing was written. Add what each line asks for.
- **Exit code 1:** the page is built and has errors. Correct them in the file, which is now the complete page.

Run the command again after every change. It never adds the shell twice.

Without Python, copy `scripts/shell.html` to the final path and fill in every `{{NAME}}`: `{{NAV_LINKS}}` takes `<a href="#short">In short</a>` for each section, `{{CONTENT}}` takes your file without its `<title>`. Tell the user that the page was not checked and not opened.
