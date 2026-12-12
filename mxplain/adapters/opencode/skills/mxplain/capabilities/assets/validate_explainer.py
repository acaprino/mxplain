#!/usr/bin/env python3
"""Zero-dependency structural & pedagogical validator for MXplain HTML explainers."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

REQUIRED_LAYERS = ("tldr", "analogy", "mechanism")
EXTERNAL_URL_RE = re.compile(r"^\s*(?:https?:)?//", re.IGNORECASE)
DATA_URI_RE = re.compile(r"^\s*data:", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}|\[UNVERIFIED\]|\bTODO:")
EM_DASH_PROSE_RE = re.compile(r"—|\s--\s|\s-\s")
CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
CSS_IMPORT_RE = re.compile(r"@import\b", re.IGNORECASE)
CSS_EXT_URL_RE = re.compile(r"url\(\s*['\"]?\s*(?:https?:)?//", re.IGNORECASE)
CSS_URL_RE = re.compile(r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*))\)""", re.IGNORECASE)
ADHD_WARN_WORDS = 75
ADHD_ERROR_WORDS = 110
SVG_NODE_BUDGET = 9
SVG_DEFS_CONTAINERS = frozenset({"defs", "symbol", "marker", "pattern", "clippath", "mask"})
JS_VALIDATABLE_TYPES = {"", "text/javascript", "application/javascript", "module"}
EMBEDDED_PLAYER_CSP = (
    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
    "img-src data: blob:; media-src data: blob:; font-src data:; connect-src 'none'; "
    "object-src 'none'; base-uri 'none'; form-action 'none'"
)
OFFLINE_CSP_DIRECTIVES = frozenset(EMBEDDED_PLAYER_CSP.split("; "))
PLAYER_SCRIPT_TYPES = JS_VALIDATABLE_TYPES | {"application/json", "application/ld+json"}

# HTML5 tags that implicitly close an open <p> element
P_CLOSING_START_TAGS = frozenset(
    {
        "p",
        "address",
        "article",
        "aside",
        "blockquote",
        "details",
        "div",
        "dl",
        "fieldset",
        "figcaption",
        "figure",
        "footer",
        "form",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "hgroup",
        "hr",
        "main",
        "menu",
        "nav",
        "ol",
        "pre",
        "section",
        "table",
        "ul",
    }
)

P_CLOSING_END_TAGS = frozenset(
    {
        "p",
        "article",
        "aside",
        "blockquote",
        "body",
        "details",
        "div",
        "footer",
        "header",
        "li",
        "main",
        "nav",
        "section",
        "td",
        "th",
    }
)

EXTERNAL_MEDIA_TAGS = frozenset({"img", "source", "audio", "video", "embed"})


class ExplainerHTMLParser(HTMLParser):
    # Older Python patch releases parse apparent tags inside these text elements.
    # Keep native character-reference handling where HTMLParser supports RCDATA.
    CDATA_CONTENT_ELEMENTS = tuple(dict.fromkeys((
        *HTMLParser.CDATA_CONTENT_ELEMENTS, "iframe", "xmp", "noembed", "noframes",
        *(() if hasattr(HTMLParser, "RCDATA_CONTENT_ELEMENTS") else ("textarea", "title")),
    )))

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.has_doctype = False
        self.html_lang: str | None = None
        self.has_utf8_charset = False
        self.has_viewport = False
        self.title_chunks: list[str] = []
        self.styles: list[str] = []
        self.scripts: list[tuple[str, str]] = []
        self.iframes: list[list[tuple[str, str | None]]] = []
        self.external_deps: list[str] = []
        self.layers: set[str] = set()
        self.has_context = False
        self.has_verification = False
        self.headings: list[int] = []
        self.paragraphs: list[str] = []
        self.tables = 0
        self.details = 0
        self.canvases = 0
        self.interactive_controls = 0
        self.svgs: list[dict[str, Any]] = []
        self.buttons: list[dict[str, Any]] = []
        self.visible_text_chunks: list[str] = []
        self.attr_values: list[str] = []
        self.seen_ids: dict[str, int] = {}
        self.mermaid_blocks = 0

        self._in_title = False
        self._in_style = False
        self._in_script = False
        self._script_type = ""
        self._style_buf: list[str] = []
        self._script_buf: list[str] = []
        self._in_p = False
        self._p_buf: list[str] = []
        self._svg_stack: list[dict[str, Any]] = []
        self._svg_defs_depth = 0
        self._in_svg_title = False
        self._svg_title_buf: list[str] = []
        self._button_stack: list[dict[str, Any]] = []
        self._aria_hidden_depth = 0
        self._aria_hidden_tag_stack: list[bool] = []

    def _flush_p(self) -> None:
        if self._in_p:
            text = " ".join("".join(self._p_buf).split())
            if text:
                self.paragraphs.append(text)
            self._p_buf = []
            self._in_p = False

    def close(self) -> None:
        self._flush_p()
        super().close()

    def handle_decl(self, decl: str) -> None:
        if decl.strip().lower().startswith("doctype html"):
            self.has_doctype = True

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        for val in attr_map.values():
            if val:
                self.attr_values.append(val)

        el_id = attr_map.get("id", "").strip()
        if el_id:
            self.seen_ids[el_id] = self.seen_ids.get(el_id, 0) + 1

        classes = set(attr_map.get("class", "").lower().split())
        if "mermaid" in classes:
            self.mermaid_blocks += 1

        if self._in_p and t in P_CLOSING_START_TAGS:
            self._flush_p()

        is_aria_hidden = attr_map.get("aria-hidden", "").strip().lower() == "true"
        void_tags = {
            "area", "base", "br", "col", "embed", "hr", "img", "input",
            "link", "meta", "param", "source", "track", "wbr",
        }
        if t not in void_tags:
            self._aria_hidden_tag_stack.append(is_aria_hidden)
            if is_aria_hidden:
                self._aria_hidden_depth += 1

        if t == "html":
            self.html_lang = attr_map.get("lang", "").strip() or None
        elif t == "meta":
            charset = attr_map.get("charset", "").strip().lower()
            if charset == "utf-8":
                self.has_utf8_charset = True
            if (
                attr_map.get("http-equiv", "").strip().lower() == "content-type"
                and "utf-8" in attr_map.get("content", "").lower()
            ):
                self.has_utf8_charset = True
            if attr_map.get("name", "").strip().lower() == "viewport" and attr_map.get("content", "").strip():
                self.has_viewport = True
        elif t == "title":
            if self._svg_stack:
                cur_svg = self._svg_stack[-1]
                if cur_svg["first_child"] is None:
                    cur_svg["first_child"] = "title"
                if el_id in ("title", "desc"):
                    cur_svg["bare_ids"].append(el_id)
                self._in_svg_title = True
                self._svg_title_buf = []
            else:
                self._in_title = True
        elif t == "style":
            self._in_style = True
            self._style_buf = []
        elif t == "script":
            src = attr_map.get("src", "").strip()
            if src and not DATA_URI_RE.match(src):
                self.external_deps.append(f"<script src='{src}'>")
            self._in_script = True
            self._script_type = attr_map.get("type", "").strip().lower().split(";", 1)[0].strip()
            self._script_buf = []
        elif t == "iframe":
            self.iframes.append(attrs)
        elif t == "link":
            href = attr_map.get("href", "").strip()
            rel = attr_map.get("rel", "").lower()
            if href and not DATA_URI_RE.match(href):
                if "stylesheet" in rel or "preload" in rel:
                    self.external_deps.append(f"<link rel='{rel}' href='{href}'>")
                elif EXTERNAL_URL_RE.match(href) and any(
                    tok in rel for tok in ("preconnect", "dns-prefetch", "icon")
                ):
                    self.external_deps.append(f"<link rel='{rel}' href='{href}'>")
        elif t in EXTERNAL_MEDIA_TAGS:
            src = attr_map.get("src", "").strip()
            if src and EXTERNAL_URL_RE.match(src):
                self.external_deps.append(f"<{t} src='{src}'>")
            if t == "img" and self._button_stack and not is_aria_hidden and self._aria_hidden_depth == 0:
                alt = attr_map.get("alt", "").strip()
                if alt:
                    self._button_stack[-1]["child_label"] = True

        layer = attr_map.get("data-layer", "").strip().lower()
        if layer:
            self.layers.add(layer)
        mxplain_role = attr_map.get("data-mxplain", "").strip().lower()
        if mxplain_role == "context":
            self.has_context = True
        elif mxplain_role == "verification":
            self.has_verification = True

        if len(t) == 2 and t[0] == "h" and t[1] in "123456":
            self.headings.append(int(t[1]))
        elif t == "p":
            self._in_p = True
            self._p_buf = []
        elif t == "table":
            self.tables += 1
        elif t == "details":
            self.details += 1
        elif t == "canvas":
            self.canvases += 1
        elif t in ("input", "select", "textarea"):
            if not (t == "input" and attr_map.get("type", "").strip().lower() == "hidden"):
                self.interactive_controls += 1
        elif t == "button":
            if attr_map.get("id", "").strip() != "theme-toggle":
                self.interactive_controls += 1
            self._button_stack.append(
                {
                    "aria_label": attr_map.get("aria-label", "").strip(),
                    "aria_labelledby": attr_map.get("aria-labelledby", "").strip(),
                    "child_label": False,
                    "text": [],
                }
            )
        elif t == "svg":
            vb_parts = attr_map.get("viewbox", "").replace(",", " ").split()
            vb_w = vb_h = None
            if len(vb_parts) == 4:
                try:
                    vb_w = float(vb_parts[2])
                    vb_h = float(vb_parts[3])
                except ValueError:
                    vb_w = vb_h = None
            svg_info = {
                "role": attr_map.get("role", "").strip().lower(),
                "aria_label": attr_map.get("aria-label", "").strip(),
                "aria_labelledby": attr_map.get("aria-labelledby", "").strip(),
                "aria_hidden": is_aria_hidden,
                "has_title": False,
                "first_child": None,
                "bare_ids": [],
                "diagonal_lines": 0,
                "node_rects": 0,
                "vb_w": vb_w,
                "vb_h": vb_h,
            }
            if (
                self._button_stack
                and not is_aria_hidden
                and (svg_info["aria_label"] or svg_info["aria_labelledby"])
            ):
                self._button_stack[-1]["child_label"] = True
            self._svg_stack.append(svg_info)
        elif self._svg_stack:
            cur_svg = self._svg_stack[-1]
            if cur_svg["first_child"] is None:
                cur_svg["first_child"] = t
            if t in SVG_DEFS_CONTAINERS:
                self._svg_defs_depth += 1
            if t in ("title", "desc") and el_id in ("title", "desc"):
                cur_svg["bare_ids"].append(el_id)
            if self._svg_defs_depth == 0:
                if t == "line":
                    try:
                        x1 = float(attr_map.get("x1", "0"))
                        y1 = float(attr_map.get("y1", "0"))
                        x2 = float(attr_map.get("x2", "0"))
                        y2 = float(attr_map.get("y2", "0"))
                        if abs(x2 - x1) >= 12 and abs(y2 - y1) >= 12:
                            cur_svg["diagonal_lines"] += 1
                    except ValueError:
                        pass
                elif t == "rect":
                    try:
                        rw = float(attr_map.get("width", "0"))
                        rh = float(attr_map.get("height", "0"))
                        is_bg = (
                            cur_svg["vb_w"]
                            and cur_svg["vb_h"]
                            and rw >= cur_svg["vb_w"] * 0.9
                            and rh >= cur_svg["vb_h"] * 0.9
                        )
                        if not is_bg and rw >= 40 and rh >= 28:
                            cur_svg["node_rects"] += 1
                    except ValueError:
                        pass

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if self._in_p and t in P_CLOSING_END_TAGS:
            self._flush_p()

        if self._aria_hidden_tag_stack:
            was_hidden = self._aria_hidden_tag_stack.pop()
            if was_hidden and self._aria_hidden_depth > 0:
                self._aria_hidden_depth -= 1

        if t == "title":
            if self._in_svg_title:
                self._in_svg_title = False
                if self._svg_stack and "".join(self._svg_title_buf).strip():
                    self._svg_stack[-1]["has_title"] = True
                    if self._button_stack and not self._svg_stack[-1]["aria_hidden"]:
                        self._button_stack[-1]["child_label"] = True
            else:
                self._in_title = False
        elif t == "style" and self._in_style:
            self._in_style = False
            self.styles.append("".join(self._style_buf))
        elif t == "script" and self._in_script:
            self._in_script = False
            content = "".join(self._script_buf).strip()
            if content:
                self.scripts.append((self._script_type, content))
        elif t == "button" and self._button_stack:
            btn = self._button_stack.pop()
            btn["text"] = " ".join("".join(btn["text"]).split())
            self.buttons.append(btn)
        elif t == "svg" and self._svg_stack:
            self.svgs.append(self._svg_stack.pop())
        elif self._svg_stack and t in SVG_DEFS_CONTAINERS and self._svg_defs_depth > 0:
            self._svg_defs_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._in_style:
            self._style_buf.append(data)
            return
        if self._in_script:
            self._script_buf.append(data)
            return
        if self._in_title:
            self.title_chunks.append(data)
        if self._in_svg_title:
            self._svg_title_buf.append(data)
        if self._in_p:
            self._p_buf.append(data)
        if self._button_stack and self._aria_hidden_depth == 0:
            self._button_stack[-1]["text"].append(data)
        self.visible_text_chunks.append(data)


def _player_css_errors(css: str) -> list[str]:
    css = CSS_COMMENT_RE.sub("", css)
    errors = []
    if CSS_IMPORT_RE.search(css):
        errors.append("CSS @import is not allowed in an embedded player.")
    for parts in CSS_URL_RE.findall(css):
        url = "".join(parts).strip()
        if url and not (url.startswith("#") or DATA_URI_RE.match(url)):
            errors.append(f"Non-inline CSS url({url[:160]}) is not allowed in an embedded player.")
    return errors


class EmbeddedPlayerHTMLParser(ExplainerHTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.errors: list[str] = []
        self._in_head = False
        self._policy_too_late = False
        self._has_offline_policy = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {key: value or "" for key, value in attrs}
        super().handle_starttag(tag, attrs)
        if len(attr_map) != len(attrs):
            self.errors.append(f"Duplicate attributes on <{tag}>.")
        if tag == "head":
            self._in_head = True
        if tag == "meta":
            self._check_meta(attr_map)
        elif tag not in {"html", "head"}:
            self._policy_too_late = True

        if tag in {"applet", "base", "embed", "frame", "iframe", "object"}:
            self.errors.append(f"Nested or external content is not allowed (<{tag}>).")
        for key, value in attr_map.items():
            self._check_attribute(tag, key, value.strip())
        if tag == "script" and self._script_type not in PLAYER_SCRIPT_TYPES:
            self.errors.append(f"Unsupported embedded <script> type '{self._script_type}'.")

    def handle_endtag(self, tag: str) -> None:
        if tag == "head":
            self._in_head = False
        super().handle_endtag(tag)

    def _check_meta(self, attrs: dict[str, str]) -> None:
        equiv = attrs.get("http-equiv", "").strip().lower()
        if equiv == "refresh":
            self.errors.append("Meta refresh is not allowed in an embedded player.")
        if equiv == "content-security-policy" and self._in_head and not self._policy_too_late:
            directives = {
                " ".join(part.split()) for part in attrs.get("content", "").split(";") if part.strip()
            }
            if directives == OFFLINE_CSP_DIRECTIVES:
                self._has_offline_policy = True

    def _check_attribute(self, tag: str, key: str, value: str) -> None:
        if key in {"style", "fill", "stroke", "filter", "mask", "clip-path"} or key.startswith("marker-"):
            self.errors.extend(_player_css_errors(value))
        if key.startswith("on"):
            self.errors.append(f"Inline event handler '{key}' is not allowed in an embedded player.")
        elif key == "src" and (tag == "script" or value and not DATA_URI_RE.match(value)):
            self.errors.append(f"Non-inline <{tag} src='{value[:160]}'> is not allowed.")
        elif key in {"poster", "background"} and value and not DATA_URI_RE.match(value):
            self.errors.append(f"Non-inline <{tag} {key}='{value[:160]}'> is not allowed.")
        elif key in {"srcset", "imagesrcset", "action", "formaction", "ping"} and value:
            self.errors.append(f"Attribute '{key}' is not allowed in an embedded player.")
        elif key in {"href", "xlink:href"} and not value.startswith("#"):
            if tag in {"a", "area", "script", "link"} or value and not DATA_URI_RE.match(value):
                self.errors.append(f"Non-inline <{tag} {key}='{value[:160]}'> is not allowed.")

    def close(self) -> None:
        super().close()
        if not self._has_offline_policy:
            self.errors.append("An offline Content-Security-Policy must appear in <head> before player content.")
        if self._in_script or self._in_style:
            self.errors.append("Unclosed inline <script> or <style> in embedded player.")
        for style in self.styles:
            self.errors.extend(_player_css_errors(style))


def _check_player_frames(
    frames: list[list[tuple[str, str | None]]], *, check_js: bool
) -> list[str]:
    errors: list[str] = []
    for idx, attrs in enumerate(frames, start=1):
        player_errors = []
        attr_map = {name: value or "" for name, value in attrs}
        srcdoc = attr_map.get("srcdoc", "")
        if len(attr_map) != len(attrs):
            player_errors.append("Duplicate attributes on <iframe>.")
        if not srcdoc.strip() or "src" in attr_map:
            player_errors.append("<iframe> requires a nonempty srcdoc and must not set src.")
        if not attr_map.get("title", "").strip():
            player_errors.append("<iframe> requires a nonempty accessible title.")
        if attr_map.get("sandbox", "").lower().split() != ["allow-scripts"]:
            player_errors.append('Use sandbox="allow-scripts" for the embedded player.')
        if (
            {"allow", "allowfullscreen", "allowpaymentrequest"} & attr_map.keys()
            or any(name.startswith("on") for name in attr_map)
        ):
            player_errors.append("<iframe> must not grant permissions or use inline event handlers.")
        if not player_errors:
            player = EmbeddedPlayerHTMLParser()
            player.feed(srcdoc)
            player.close()
            player_errors.extend(player.errors)
            if any(script_type in JS_VALIDATABLE_TYPES for script_type, _ in player.scripts):
                if check_js:
                    js_errors, js_warnings = _check_js_syntax(player.scripts)
                    player_errors.extend(js_errors + js_warnings)
                else:
                    player_errors.append("Embedded player JavaScript syntax checking cannot be skipped.")
        errors.extend(f"Embedded player #{idx}: {error}" for error in player_errors)
    return errors


def _extract_js_error_summary(stderr: str) -> str:
    lines = [ln.strip() for ln in stderr.splitlines() if ln.strip()]
    for ln in lines:
        if re.match(r"^(?:SyntaxError|ReferenceError|TypeError|Error):", ln):
            return ln
    for ln in reversed(lines):
        if not ln.startswith(("at ", "Node.js ")):
            return ln
    return "syntax error"


def _check_js_syntax(scripts: list[tuple[str, str]]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    js_blocks = [
        (idx, stype, code)
        for idx, (stype, code) in enumerate(scripts, start=1)
        if stype in JS_VALIDATABLE_TYPES
    ]
    if not js_blocks:
        return errors, warnings

    node = shutil.which("node")
    if not node:
        warnings.append("Node.js not found on PATH: skipped inline JavaScript syntax check.")
        return errors, warnings

    for idx, stype, code in js_blocks:
        cmd = [node]
        if stype == "module":
            cmd.append("--input-type=module")
        cmd.append("--check")
        try:
            proc = subprocess.run(
                cmd,
                input=code,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            warnings.append(f"Inline <script> #{idx} JS syntax check could not complete: {exc}")
            continue

        if proc.returncode != 0:
            summary = _extract_js_error_summary(proc.stderr or proc.stdout)
            errors.append(f"Inline <script> #{idx} failed JS syntax check: {summary}")
    return errors, warnings


def validate_html(html_text: str, *, check_js: bool = True) -> dict[str, Any]:
    parser = ExplainerHTMLParser()
    parser.feed(html_text)
    parser.close()

    errors: list[str] = []
    warnings: list[str] = []

    # 1. Document & offline self-containment checks
    if not parser.has_doctype:
        errors.append("Missing <!DOCTYPE html> declaration.")
    if not parser.html_lang:
        errors.append("Missing lang attribute on <html>.")
    if not parser.has_utf8_charset:
        errors.append("Missing <meta charset='utf-8'>.")
    if not parser.has_viewport:
        errors.append("Missing responsive <meta name='viewport' content='...'>.")
    if not "".join(parser.title_chunks).strip():
        errors.append("Missing or empty <title> element.")
    for dep in parser.external_deps:
        errors.append(f"External or non-inline dependency violates self-contained rule: {dep}")
    errors.extend(_check_player_frames(parser.iframes, check_js=check_js))

    clean_css = CSS_COMMENT_RE.sub("", "\n".join(parser.styles))
    if CSS_IMPORT_RE.search(clean_css):
        errors.append("External dependency violates self-contained rule: CSS @import found in <style>.")
    if CSS_EXT_URL_RE.search(clean_css):
        errors.append("External dependency violates self-contained rule: remote url(...) found in <style>.")

    # 2. Unresolved placeholders across visible text, attributes, and inline scripts
    scan_corpus = "\n".join(
        [
            " ".join(parser.visible_text_chunks),
            "\n".join(parser.attr_values),
            "\n".join(code for _, code in parser.scripts),
        ]
    )
    placeholders = sorted(set(PLACEHOLDER_RE.findall(scan_corpus)))
    if placeholders:
        errors.append(f"Unresolved placeholder or unverified marker found: {', '.join(placeholders)}")

    # 3. Required 3-layer Feynman structure, Context orientation & Verification Ledger
    for req in REQUIRED_LAYERS:
        if req not in parser.layers:
            errors.append(f"Missing required explainer layer: data-layer='{req}'.")
    if not parser.has_context:
        errors.append("Missing upfront Context & Impact block (data-mxplain='context').")
    if not parser.has_verification:
        errors.append("Missing Verification Ledger block (data-mxplain='verification').")

    # 4. Heading hierarchy
    h1_count = sum(1 for lvl in parser.headings if lvl == 1)
    if h1_count == 0:
        errors.append("Missing top-level <h1> heading.")
    elif h1_count > 1:
        errors.append(f"Expected exactly one <h1>, found {h1_count}.")
    elif parser.headings and parser.headings[0] != 1:
        errors.append(f"First heading must be <h1>, found <h{parser.headings[0]}>.")

    prev_level: int | None = None
    for lvl in parser.headings:
        if prev_level is not None and lvl > prev_level + 1:
            errors.append(f"Skipped heading level: h{prev_level} followed directly by h{lvl}.")
        prev_level = lvl

    # 5. ADHD paragraph chunking & natural-prose checks
    max_words = 0
    em_dash_paragraphs: list[int] = []
    for idx, text in enumerate(parser.paragraphs, start=1):
        words = len(text.split())
        if words > max_words:
            max_words = words
        if words > ADHD_ERROR_WORDS:
            errors.append(
                f"ADHD wall-of-text violation: paragraph #{idx} has {words} words (hard limit {ADHD_ERROR_WORDS})."
            )
        elif words > ADHD_WARN_WORDS:
            warnings.append(
                f"Long paragraph #{idx} has {words} words (target <= {ADHD_WARN_WORDS} words for ADHD scannability)."
            )
        if EM_DASH_PROSE_RE.search(text):
            em_dash_paragraphs.append(idx)

    if em_dash_paragraphs:
        warnings.append(
            f"Prose dash-connector tell found in paragraph(s) {em_dash_paragraphs}: replace em-dashes/spaced hyphens with commas, colons, parentheses, or a new sentence."
        )

    # 6. Visuals, interactive controls & comparison tables
    meaningful_svgs = [s for s in parser.svgs if not s["aria_hidden"]]
    if not meaningful_svgs and parser.canvases == 0:
        errors.append("Missing operable visual figure (non-decorative <svg> or <canvas>).")
    if parser.interactive_controls == 0:
        errors.append("Missing interactive controls (<button>, <input>, or <select> beyond theme toggle).")
    if parser.tables == 0:
        errors.append("Missing X-vs-Y comparison <table>.")
    if parser.details == 0:
        warnings.append("No collapsible <details> block found for optional prerequisites or deep dives.")

    # 7. Accessibility, editorial SVG craft & design-system CSS checks
    dup_ids = sorted(k for k, cnt in parser.seen_ids.items() if cnt > 1)
    if dup_ids:
        errors.append(f"Duplicate id attribute(s) found (breaks aria-labelledby): {', '.join(dup_ids)}")
    if parser.mermaid_blocks > 0:
        errors.append(
            f"Raw .mermaid diagram container found ({parser.mermaid_blocks}): hand-craft inline SVG instead of Mermaid blocks."
        )

    for idx, svg in enumerate(parser.svgs, start=1):
        if svg["aria_hidden"]:
            continue
        has_name = bool(svg["aria_label"] or svg["aria_labelledby"] or svg["has_title"])
        if svg["role"] != "img" or not has_name:
            errors.append(
                f"Accessible label missing on <svg> #{idx}: set role='img' with aria-labelledby/<title> or aria-label, or aria-hidden='true'."
            )
        if svg["bare_ids"]:
            errors.append(
                f"<svg> #{idx} uses bare id(s) {sorted(set(svg['bare_ids']))}: prefix SVG title/desc IDs (e.g., '<slug>-title', '<slug>-desc')."
            )
        if svg["diagonal_lines"] > 0:
            warnings.append(
                f"<svg> #{idx} has {svg['diagonal_lines']} diagonal <line> connector(s): prefer rounded orthogonal or curved <path> connectors."
            )
        if svg["node_rects"] > SVG_NODE_BUDGET:
            warnings.append(
                f"<svg> #{idx} exceeds the {SVG_NODE_BUDGET}-node complexity budget ({svg['node_rects']} node boxes): split into Overview + Detail."
            )

    for idx, btn in enumerate(parser.buttons, start=1):
        if not (btn["text"] or btn["aria_label"] or btn["aria_labelledby"] or btn["child_label"]):
            errors.append(f"<button> #{idx} has no accessible text or aria-label.")

    css_lower = clean_css.lower()
    if ":focus-visible" not in css_lower:
        errors.append("Missing :focus-visible keyboard focus style in <style>.")
    if "prefers-reduced-motion" not in css_lower:
        errors.append("Missing @media (prefers-reduced-motion: reduce) rule in <style>.")
    if "tabular-nums" not in css_lower:
        warnings.append("No font-variant-numeric: tabular-nums rule found for numeric readouts.")

    # 8. Optional inline JS syntax check
    if check_js:
        js_errors, js_warnings = _check_js_syntax(parser.scripts)
        errors.extend(js_errors)
        warnings.extend(js_warnings)

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "stats": {
            "layers_found": sorted(parser.layers),
            "paragraphs": len(parser.paragraphs),
            "max_paragraph_words": max_words,
            "svgs": len(meaningful_svgs),
            "canvases": parser.canvases,
            "tables": parser.tables,
            "details": parser.details,
            "scripts": len(parser.scripts),
            "embedded_players": len(parser.iframes),
            "visualize_players": sum(
                "data-mxplain-visualize" in dict(attrs) for attrs in parser.iframes
            ),
        },
    }


def validate_file(path: Path, *, check_js: bool = True) -> dict[str, Any]:
    try:
        html_text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return {
            "ok": False,
            "file": str(path),
            "errors": [f"Could not read HTML file '{path}': {exc}"],
            "warnings": [],
            "stats": {},
        }
    result = validate_html(html_text, check_js=check_js)
    result["file"] = str(path)
    return result


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(
        description="Validate a self-contained MXplain interactive HTML explainer."
    )
    ap.add_argument("html_file", type=Path, help="Path to the HTML explainer file.")
    ap.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    ap.add_argument("--no-js", action="store_true", help="Skip inline JS syntax verification.")
    args = ap.parse_args(argv)

    if not args.html_file.is_file():
        print(f"ERROR: File not found: {args.html_file}", file=sys.stderr)
        return 2

    result = validate_file(args.html_file, check_js=not args.no_js)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        status = "PASS" if result["ok"] else "FAIL"
        print(f"[{status}] {args.html_file}")
        for err in result["errors"]:
            print(f"  ERROR: {err}")
        for warn in result["warnings"]:
            print(f"  WARN:  {warn}")
        stats = result["stats"]
        if stats:
            print(
                f"  STATS: layers={len(stats['layers_found'])}/{len(REQUIRED_LAYERS)}, "
                f"paragraphs={stats['paragraphs']} (max {stats['max_paragraph_words']}w), "
                f"visuals={stats['svgs'] + stats['canvases']}, tables={stats['tables']}"
            )

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
