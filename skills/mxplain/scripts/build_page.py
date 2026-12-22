#!/usr/bin/env python3
"""Put the page shell around the content of an explainer, in place, then validate the page."""

from __future__ import annotations

import argparse
import codecs
import html
import os
import re
import shutil
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

import validate_explainer

SHELL = Path(__file__).with_name("shell.html")
COMPLETE_PAGE_RE = re.compile(r"\s*(?:<!--(?:(?!-->).)*-->\s*)*<(?:!doctype|html)\b", re.IGNORECASE | re.DOTALL)
TITLE_RE = re.compile(r"\s*<title\b[^>]*>(.*?)</title\s*>\s*", re.IGNORECASE | re.DOTALL)
MAIN_ATTRIBUTES = {
    "lang": "the language of the page, such as en",
    "data-skip-label": "the text of the link that skips the navigation",
    "data-nav-label": "the name of the navigation",
    "data-theme-label": "the text of the button for the dark theme",
}


class ContentParser(HTMLParser):
    """Collects the attributes of <main> and of the sections that are layers."""

    def __init__(self, content: str) -> None:
        super().__init__()
        self.main: dict[str, str] | None = None
        self.layers: list[dict[str, str]] = []
        self.feed(content)
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {name: (value or "").strip() for name, value in attrs}
        if tag == "main":
            self.main = values
        elif tag == "section" and "data-layer" in values:
            self.layers.append(values)


def find_problems(title: str, page: ContentParser) -> list[str]:
    """Say, one line each, what the content still needs."""
    problems = []
    if not title:
        problems.append("Start the file with <title>the title of the page</title>.")
    if page.main is None:
        attributes = " ".join(f'{name}="..."' for name in MAIN_ATTRIBUTES)
        problems.append(f"Put the content inside <main {attributes}> and </main>.")
    else:
        problems += [
            f'Add {name}="..." to <main>: {meaning}.'
            for name, meaning in MAIN_ATTRIBUTES.items()
            if not page.main.get(name)
        ]
    for layer in page.layers:
        section = f'<section data-layer="{layer["data-layer"]}">'
        if not layer.get("id"):
            problems.append(f'Add id="..." to {section}: the navigation links to it.')
        if not layer.get("data-nav"):
            problems.append(f'Add data-nav="..." to {section}: its short name in the navigation.')
    present = {layer["data-layer"] for layer in page.layers}
    problems += [
        f'Add <section id="..." data-layer="{name}" data-nav="...">.'
        for name in validate_explainer.REQUIRED_LAYERS
        if name not in present
    ]
    return problems


def build_page(content: str) -> str:
    """Return the complete page, or raise ValueError with one line for each thing to add."""
    match = TITLE_RE.match(content)
    title = html.unescape(match[1]).strip() if match else ""
    page = ContentParser(content)
    problems = find_problems(title, page)
    if problems:
        raise ValueError("\n".join(problems))

    newline = "\r\n" if "\r\n" in content else "\n"
    fields = {
        "LANG": html.escape(page.main["lang"]),
        "TITLE": html.escape(title),
        "SKIP_LABEL": html.escape(page.main["data-skip-label"]),
        "NAV_LABEL": html.escape(page.main["data-nav-label"]),
        "THEME_LABEL": html.escape(page.main["data-theme-label"]),
        "NAV_LINKS": newline.join(
            f'<a href="#{html.escape(layer["id"])}">{html.escape(layer["data-nav"])}</a>'
            for layer in page.layers
        ),
        "CONTENT": content[match.end():],
    }
    shell = SHELL.read_text(encoding="utf-8").replace("\n", newline)
    # One pass over the shell: a marker that the content itself contains is never looked at.
    return re.sub(r"\{\{(\w+)\}\}", lambda marker: fields[marker[1]], shell)


def replace_file(path: Path, data: bytes) -> None:
    """Write the file in one step, so that a failure leaves the old one whole."""
    handle, draft = tempfile.mkstemp(dir=path.parent, prefix="mxplain-")
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(data)
        shutil.copymode(path, draft)
        os.replace(draft, path)
    finally:
        Path(draft).unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", type=Path, help="the content file, which becomes the complete page")
    path = parser.parse_args(argv).page
    try:
        data = path.read_bytes()
        text = data.decode("utf-8-sig")
        if not COMPLETE_PAGE_RE.match(text):
            mark = codecs.BOM_UTF8 if data.startswith(codecs.BOM_UTF8) else b""
            replace_file(path, mark + build_page(text).encode("utf-8"))
    except UnicodeDecodeError:
        print(f"Save {path} as UTF-8.", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2
    return validate_explainer.main([str(path)])


if __name__ == "__main__":
    raise SystemExit(main())
