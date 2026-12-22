#!/usr/bin/env python3
"""Zero-dependency validator for MXplain HTML explainers.

It reads the HTML, then opens the page in an installed Chrome, Edge or Chromium, at the width of a phone and of a
desktop, and uses every control as a reader would.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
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
JS_VALIDATABLE_TYPES = {"", "text/javascript", "application/javascript", "module"}
EMBEDDED_PLAYER_CSP = (
    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
    "img-src data: blob:; media-src data: blob:; font-src data:; connect-src 'none'; "
    "object-src 'none'; base-uri 'none'; form-action 'none'"
)
OFFLINE_CSP_DIRECTIVES = frozenset(EMBEDDED_PLAYER_CSP.split("; "))
PLAYER_SCRIPT_TYPES = JS_VALIDATABLE_TYPES | {"application/json", "application/ld+json"}

BROWSER_NAMES = (
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "microsoft-edge", "msedge",
)
WINDOWS_BROWSERS = (
    "Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe", "Chromium/Application/chrome.exe",
)
MAC_BROWSERS = ("Google Chrome", "Microsoft Edge", "Chromium")
# Inside Playwright's folder: the whole browser first, then the one that only runs headless.
PLAYWRIGHT_BROWSERS = (
    "chromium-*/*/chrome", "chromium-*/*/chrome.exe", "chromium-*/*/*.app/Contents/MacOS/*",
    "chromium_headless_shell-*/*/chrome-headless-shell", "chromium_headless_shell-*/*/chrome-headless-shell.exe",
    "chromium_headless_shell-*/*/headless_shell", "chromium_headless_shell-*/*/headless_shell.exe",
)

BROWSER_SECONDS = 60
MIN_LABEL_PIXELS = 11
DESKTOP_HEIGHT = 900
# What may precede <html>, read as a browser reads it: a comment also ends at --!>.
PREAMBLE_RE = re.compile(
    r"[\t\n\f\r ]*(?:(?:<!--(?:-?>|.*?--!?>)|<(?!!--)[!?][^>]*>)[\t\n\f\r ]*)*", re.DOTALL
)

# The page is untrusted, so each copy has one way to send its result: a port that its probe hands over before any
# script of the page runs. The answer is written as ASCII without < > &, so nothing in it can end the <pre>.
# Virtual time skips every wait and hardly draws, but it stands still while a request is on its way: that is how the
# wrapper waits for a frame, because the page's own policy may forbid it any request.
WRAPPER = r"""<!doctype html><meta charset="utf-8"><title>MXplain</title>
<style>body { margin: 0; white-space: nowrap } iframe { border: 0 }</style><pre></pre>
<script>
const ports = new Map(), results = {}, dot = URL.createObjectURL(new Blob(['.']));
async function nextFrame() {
  let drawn = false;
  requestAnimationFrame(() => { drawn = true; });
  for (let i = 0; !drawn && i < 500; i++) await fetch(dot);
}
addEventListener('message', ({ source, ports: [port] }) => {
  const frame = [...document.querySelectorAll('iframe')].find(({ contentWindow }) => contentWindow === source);
  if (!frame || ports.has(frame)) return;
  ports.set(frame, port);
  port.onmessage = async ({ data }) => {
    if (data === 'draw') return port.postMessage(await nextFrame());
    results[frame.width] = data;
    frame.remove();
    if (document.querySelector('iframe')) return;
    document.querySelector('pre').textContent = JSON.stringify(results)
      .replace(/[^ -~]|[<>&]/g, char => '\\u' + char.charCodeAt(0).toString(16).padStart(4, '0'));
  };
});
</script>
<iframe src="page.html" width="390" height="844" sandbox="allow-scripts allow-same-origin allow-forms"></iframe>
<iframe src="page.html" width="1280" height="900" sandbox="allow-scripts allow-same-origin allow-forms"></iframe>
"""

# Runs before the page's own scripts, which may give names like Event or performance another meaning.
PROBE = r"""(() => {
  'use strict';
  document.currentScript.remove();
  const { port1, port2 } = new MessageChannel();
  let drawn;
  port1.onmessage = () => drawn();
  parent.postMessage('', '*', [port2]);
  const send = port1.postMessage.bind(port1);
  const { Event, Map, Math, Promise, Set, String, getComputedStyle, performance, setTimeout } = window;

  const errors = [], broken = [], used = [];
  // Dead controls and endless animations cost real time, of which there is only so much.
  let overflow = null, cut = null, current = null, acted = false, patience = 300;
  const tidy = text => text.replace(/\s+/g, ' ').trim().slice(0, 60);
  const fail = (error, line) => {
    const text = String(error).slice(0, 500);
    if (errors.length > 9 || errors.some(known => known.text === text)) return;
    errors.push({ text, line: +(/page\.html:(\d+):/.exec(error.stack)?.[1] ?? line), control: current });
  };
  // Without an error object it is a missing file or a harmless notice of ResizeObserver.
  addEventListener('error', event => { if (event.error) fail(event.error, event.lineno); }, true);
  addEventListener('unhandledrejection', ({ reason }) => {
    if (!/^(NotAllowed|Abort)Error$/.test(reason?.name)) fail(reason ?? 'Promise rejected without a reason', 0);
  }, true);

  // What a control asks of the browser is an effect too, though the markup does not show it.
  for (const owner of [Element.prototype, window]) {
    for (const name of ['animate', 'scroll', 'scrollBy', 'scrollIntoView', 'scrollTo']) {
      const native = owner[name];
      if (native) owner[name] = function (...args) {
        acted = true;
        // Smooth scrolling would go on for many frames, in the turn of other controls.
        return native.apply(this, args.map(arg => arg?.behavior ? { ...arg, behavior: 'instant' } : arg));
      };
    }
  }
  // Of these nothing may stop the run or leave the page.
  window.alert = window.print = window.open = () => { acted = true; };
  window.confirm = () => (acted = true);
  window.prompt = (_, text = '') => { acted = true; return text; };
  Element.prototype.requestFullscreen = async () => { acted = true; };
  if (navigator.clipboard) navigator.clipboard.write = navigator.clipboard.writeText = async () => { acted = true; };
  window.navigation?.addEventListener('navigate', event => {
    if (!event.destination.sameDocument) event.preventDefault();
    if (event.destination.sameDocument || event.navigationType === 'reload') acted = true;
  });

  // Virtual time hardly draws, so animation frames become timers. A page that never stops drawing gets fewer of
  // them after a while: its clock runs on, its work does not.
  let frames = 0;
  window.requestAnimationFrame = draw => setTimeout(() => draw(performance.now()), ++frames > 300 ? 500 : 16);
  window.cancelAnimationFrame = clearTimeout;
  const sleep = ms => new Promise(done => setTimeout(done, ms));
  // A view transition would wait for the browser to draw until it fails.
  if (document.startViewTransition) {
    document.startViewTransition = change => {
      const done = sleep(0).then(() => (change?.update ?? change)?.());
      return { ready: done, finished: done, updateCallbackDone: done, skipTransition() {} };
    };
  }
  // Transitions, observers and workers follow the frames the browser draws, not the timers.
  async function realFrames() {
    for (let i = 0; i < 3 && patience > 0; i++, patience--) {
      await new Promise(done => { drawn = done; send('draw'); });
      for (const animation of document.getAnimations()) {
        try { if (animation.playState === 'running') animation.finish(); } catch { /* An endless one refuses. */ }
      }
      await sleep(500);
    }
  }
  // Otherwise a WebGL canvas is empty again when its pixels are compared.
  const { getContext } = HTMLCanvasElement.prototype;
  HTMLCanvasElement.prototype.getContext = function (type, options) {
    return getContext.call(this, type, { ...options, preserveDrawingBuffer: true });
  };
  const pixels = canvas => { try { return canvas.toDataURL(); } catch { return ''; } };

  const visible = element => element.checkVisibility({ checkVisibilityCSS: true });
  const controls = () => [...(document.querySelector('main') || document.body)
    .querySelectorAll('button, input:not([type=hidden]), select, textarea')]
    .filter(control => control.id !== 'theme-toggle' && !control.matches(':disabled') && !control.readOnly && visible(control));

  function describe(element) {
    const mark = ['id', 'class'].find(name => element.getAttribute(name));
    return `<${element.localName}` + (mark ? ` ${mark}="${element.getAttribute(mark)}">` : `> '${tidy(element.textContent)}'`);
  }

  function nameOf(control) {
    const label = control.labels?.[0]?.cloneNode(true);
    for (const field of label?.querySelectorAll('select, textarea') ?? []) field.remove();
    return tidy(control.getAttribute('aria-label') || label?.textContent || (control.matches('button') && control.innerText) || '')
      || describe(control);
  }

  // What a reader can see outside the control, and the words of a button, because Pause may become Resume.
  function look(control) {
    const seen = [control.matches('button') && control.textContent];
    for (const element of document.querySelectorAll('*')) {
      if (control.contains(element)) continue;
      seen.push(element.tagName, visible(element));
      for (const { name, value } of element.attributes) seen.push(name, value);
      seen.push([...element.childNodes].map(node => node.nodeType === 3 ? node.nodeValue : '<').join(''));
      if ('value' in element && !(element.type === 'radio' && element.name === control.name)) seen.push(element.value, element.checked);
      if (element.localName === 'canvas') seen.push(pixels(element));
    }
    return seen.join('\n');
  }

  // An animation that plays step by step is over when nothing has changed for two seconds.
  async function settled(control) {
    let last = look(control);
    for (let i = 0; i < 5; i++, patience -= 10) {
      await sleep(2000);
      const now = look(control);
      if (now === last || patience <= 0) return now;
      last = now;
    }
    return last;
  }

  async function changed(control, before) {
    for (const wait of [100, 300, 800]) {
      await sleep(wait);
      if (acted || look(control) !== before) return true;
    }
    return false;
  }

  // The value farthest from the first one comes last, so that a reset has something to undo.
  function actions({ control, start }) {
    const set = (key, value) => () => {
      control[key] = value;
      for (const type of ['input', 'change']) control.dispatchEvent(new Event(type, { bubbles: true }));
    };
    const each = (key, values) => values.sort((a, b) => Math.abs(a - start) - Math.abs(b - start)).map(value => set(key, value));
    if (control.matches('button, [type=checkbox], [type=radio], [type=button], [type=submit], [type=reset]')) return [() => control.click()];
    if (control.matches('select')) return each('selectedIndex', [...control.options].filter(o => !o.matches(':disabled')).map(o => o.index));
    if (control.matches('[type=range], [type=number]')) {
      const step = control.step === 'any' ? 0 : +control.step || 1, isRange = control.type === 'range';
      const low = control.min !== '' ? +control.min : isRange ? 0 : start - step;
      const high = control.max !== '' ? +control.max : isRange ? 100 : start + step;
      const middle = step ? low + Math.round((high - low) / 2 / step) * step : (low + high) / 2;
      return each('value', [low, high, +middle.toFixed(10)]);
    }
    return control.selectionStart === null ? [] : [set('value', control.value.slice(0, -1) || 'a')];
  }

  function recordOf(control) {
    let record = used.find(known => known.control === control);
    if (record) return record;
    // A page may draw its controls again, with another number in the name.
    const label = nameOf(control), withoutNumbers = text => text.replace(/\d+/g, '');
    record = used.find(known => !known.control.isConnected && withoutNumbers(known.label) === withoutNumbers(label));
    if (!record) {
      const twins = used.filter(known => known.label === label).length;
      record = {
        label, name: twins ? `${label} (${twins + 1})` : label, acts: 0, changed: false,
        start: control.matches('select') ? control.selectedIndex : +control.value || 0,
      };
      used.push(record);
    }
    record.control = control;
    return record;
  }

  const labels = () => [...document.querySelectorAll('svg text:not(defs *, symbol *)')]
    .filter(text => text.textContent.trim() && text.getBoundingClientRect().width && visible(text));

  // Whether the box around a drawing, or else the page, cuts this label. What can be scrolled into view is not cut.
  function isCut(text) {
    const page = document.documentElement;
    let box = text.ownerSVGElement;
    while (box !== page && getComputedStyle(box).overflowX === 'visible') box = box.parentElement;
    let { left, top, right, bottom } = box.getBoundingClientRect();
    if (box === page || /auto|scroll/.test(getComputedStyle(box).overflowX)) {
      if (box !== page) { left -= box.scrollLeft; top -= box.scrollTop; }
      right = Math.max(right, left + box.scrollWidth);
      bottom = Math.max(bottom, top + box.scrollHeight);
    }
    const { x, y, width, height } = text.getBBox(), { a, b, c, d, e, f } = text.getScreenCTM();
    // A line is taller than its letters.
    return [x, x + width].some(u => [y + height / 4, y + height * 3 / 4].some(v => {
      const across = a * u + c * v + e, down = b * u + d * v + f;
      return across < left - 1 || across > right + 1 || down < top - 1 || down > bottom + 1;
    }));
  }

  const extraWidth = () => document.documentElement.scrollWidth - document.documentElement.clientWidth;

  // The innermost element that is too wide with everything around it hidden.
  function tooWide() {
    const styles = new Map();
    const hide = element => {
      if (!styles.has(element)) styles.set(element, element.getAttribute('style'));
      element.style.setProperty('display', 'none', 'important');
    };
    const show = element => {
      const style = styles.get(element);
      if (style === null) element.removeAttribute('style'); else element.setAttribute('style', style);
    };
    let found = document.body;
    for (let next = found; next;) {
      found = next;
      const children = [...found.children];
      children.forEach(hide);
      next = extraWidth() > 1 ? null : children.find(child => {
        show(child);
        const wide = extraWidth() > 1;
        if (!wide) hide(child);
        return wide;
      });
    }
    for (const element of styles.keys()) show(element);
    return found.closest('table') || found;
  }

  async function inspect() {
    // Something may be sliding in, which is over in a moment.
    if (!overflow && extraWidth() > 1) await realFrames();
    const extra = extraWidth();
    if (!overflow && extra > 1) overflow = { pixels: extra, element: describe(tooWide()), control: current };
    const label = !cut && labels().find(isCut);
    if (label) cut = { words: tidy(label.textContent), control: current };
    for (const [word] of document.body.innerText.matchAll(/\b(?:NaN|undefined|Infinity)\b/g)) {
      if (!broken.some(known => known.word === word)) broken.push({ word, control: current });
    }
  }

  async function operate(record, wait) {
    const { control } = record;
    let before = look(control);
    for (const act of actions(record)) {
      if (!control.isConnected) break;
      current = record.name;
      acted = false;
      record.acts++;
      act();
      if (await changed(control, before)) {
        record.changed = true;
        before = await settled(control);
      }
      await inspect();
    }
    if (!wait) return;
    // What comes late belongs to this control, not to the next one.
    await realFrames();
    if (look(control) !== before) record.changed = true;
    await inspect();
  }

  addEventListener('load', async () => {
    try {
      document.documentElement.style.scrollBehavior = 'auto';
      await realFrames();
      await settled(document.head);
      const sizes = labels().map(text => {
        const { a, b, c, d } = text.getScreenCTM();
        const units = [text, ...text.querySelectorAll('*')]
          .filter(part => [...part.childNodes].some(node => node.nodeType === 3 && node.nodeValue.trim()))
          .map(part => parseFloat(getComputedStyle(part).fontSize));
        return [Math.min(Math.hypot(a, b), Math.hypot(c, d)) * Math.max(...units), tidy(text.textContent)];
      });
      const first = Math.min(...controls().map(control => control.getBoundingClientRect().bottom + window.scrollY));
      await inspect();
      for (const details of document.querySelectorAll('details')) {
        details.name = '';
        details.open = true;
      }
      await realFrames();
      await settled(document.head);
      await inspect();
      for (const round of [1, 2]) {
        const done = new Set();
        const next = () => controls().filter(control => !control.matches('[data-visualize-toggle]')).map(recordOf)
          .find(record => !done.has(record));
        for (let record; done.size < 200 && (record = next());) {
          done.add(record);
          await operate(record, round === 1 || used.some(({ changed }) => !changed));
          // A Back or Reset button works only after another control has moved something.
          if (round === 1 || !record.changed) continue;
          for (const silent of used) {
            if (!silent.changed && patience-- > 0 && controls().includes(silent.control)) await operate(silent, false);
          }
        }
      }
      send({
        errors, broken, overflow, cut, sizes, first,
        controls: used.filter(({ acts }) => acts).map(({ name, changed }) => [name, changed]),
      });
    } catch (error) {
      send(String(error));
    }
  });
})();"""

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
        self.audit_pending = False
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
            if attr_map.get("data-audit", "").strip().lower() == "pending":
                self.audit_pending = True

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
            svg_info = {
                "role": attr_map.get("role", "").strip().lower(),
                "aria_label": attr_map.get("aria-label", "").strip(),
                "aria_labelledby": attr_map.get("aria-labelledby", "").strip(),
                "aria_hidden": is_aria_hidden,
                "has_title": False,
                "first_child": None,
                "bare_ids": [],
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
            if t in ("title", "desc") and el_id in ("title", "desc"):
                cur_svg["bare_ids"].append(el_id)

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

    # 3. The three layers, the context block and the verification block
    for req in REQUIRED_LAYERS:
        if req not in parser.layers:
            errors.append(f"Missing required explainer layer: data-layer='{req}'.")
    if not parser.has_context:
        errors.append("Missing upfront Context & Impact block (data-mxplain='context').")
    if not parser.has_verification:
        errors.append("Missing Verification Ledger block (data-mxplain='verification').")
    if parser.audit_pending:
        warnings.append(
            "The verification block still has data-audit='pending': check the claims against their sources, write the outcome in the block and update the attribute."
        )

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


def find_browser() -> str | None:
    """Return the path of Chrome, Edge or Chromium, or None. CHROME_PATH comes before any search."""
    if configured := os.environ.get("CHROME_PATH"):
        return configured
    for name in BROWSER_NAMES:
        if found := shutil.which(name):
            return found

    home = Path(os.path.expanduser("~"))
    folders = [os.environ.get(name) for name in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    places = [Path(folder, browser) for browser in WINDOWS_BROWSERS for folder in folders if folder]
    if sys.platform == "win32":
        cache = os.environ.get("LOCALAPPDATA") or home / "AppData/Local"
    elif sys.platform == "darwin":
        cache = home / "Library/Caches"
        places += [
            Path(folder, f"Applications/{name}.app/Contents/MacOS/{name}") for name in MAC_BROWSERS for folder in ("/", home)
        ]
    else:
        cache = os.environ.get("XDG_CACHE_HOME") or home / ".cache"

    playwright = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or Path(cache, "ms-playwright"))

    def revision(path: Path) -> int:
        return int(re.sub(r"\D", "", path.relative_to(playwright).parts[0]) or 0)

    for pattern in PLAYWRIGHT_BROWSERS:
        places += sorted(playwright.glob(pattern), key=revision, reverse=True)
    return next((str(place) for place in places if place.is_file()), None)


class PageNotOpened(Exception):
    """The page could not be used in a browser; the message says why."""


def _run_browser(command: list[str], folder: Path) -> int:
    # Files, because a pipe would stay open as long as any process of a stopped browser.
    with open(folder / "out", "wb") as out, open(folder / "err", "wb") as err:
        browser = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=out, stderr=err, start_new_session=True)
    try:
        return browser.wait(BROWSER_SECONDS)
    except BaseException:
        # CHROME_PATH may name a script, so stop what it has started as well.
        if os.name == "posix":
            os.killpg(browser.pid, signal.SIGKILL)
        browser.kill()
        browser.wait()
        raise


def _open_page(html_text: str) -> dict[str, Any]:
    """Use a copy of the page in a headless browser and return what the probe saw, by width."""
    browser = find_browser()
    if not browser:
        raise PageNotOpened("no Chrome, Edge or Chromium was found")
    start = PREAMBLE_RE.match(html_text).end()
    folder = Path(tempfile.mkdtemp(prefix="mxplain-"))
    command = [
        browser, "--headless", f"--user-data-dir={folder / 'profile'}", "--no-first-run", "--hide-scrollbars",
        "--window-size=1800,1200", "--host-resolver-rules=MAP * ~NOTFOUND",
        # From version 159 on, a headless Chrome has WebGL only with this flag.
        "--enable-unsafe-swiftshader",
        "--webrtc-ip-handling-policy=disable_non_proxied_udp", "--virtual-time-budget=36000000",
        "--dump-dom", (folder / "wrapper.html").as_uri(),
    ]
    try:
        copy = f"{html_text[:start]}<script>{PROBE}</script>{html_text[start:]}"
        (folder / "page.html").write_text(copy, encoding="utf-8")
        (folder / "wrapper.html").write_text(WRAPPER, encoding="utf-8")
        code = _run_browser(command, folder)
        answer = re.search(rb"<pre>(.+?)</pre>", (folder / "out").read_bytes())
        if not answer:
            complaint = (folder / "err").read_text(encoding="utf-8", errors="replace") if code else ""
            raise PageNotOpened(_plain(complaint) or f"the browser stopped with code {code} and no answer")
        return json.loads(answer[1])
    except subprocess.TimeoutExpired:
        raise PageNotOpened(f"no answer after {BROWSER_SECONDS} seconds: a loop that never ends or a slow machine") from None
    except OSError as exc:
        raise PageNotOpened(str(exc)) from exc
    finally:
        for _ in range(20):
            shutil.rmtree(folder, ignore_errors=True)
            if not folder.exists():
                break
            time.sleep(0.1)


def _plain(value: Any, limit: int = 240) -> str:
    """Return text that comes from the page or the browser as one printable line."""
    text = " ".join("".join(char if char.isprintable() else " " for char in str(value)[:2000]).split())
    return text if len(text) <= limit else f"{text[:limit]}..."


def _page_findings(
    seen: dict[str, Any], html_text: str, known_errors: list[str]
) -> tuple[list[str], list[str], dict[str, Any]]:
    """Turn what the probe saw into errors, warnings and measurements."""
    phone, desktop = seen["390"], seen["1280"]
    for failure in (phone, desktop):
        if isinstance(failure, str):
            raise PageNotOpened(f"the check stopped with {_plain(failure)}")
    errors: list[str] = []
    warnings: list[str] = []

    def when(control: Any) -> str:
        return f"after using '{_plain(control)}'" if control else "when the page opens"

    for error in phone["errors"] + desktop["errors"]:
        text = _plain(error["text"])
        line = int(error["line"]) - PROBE.count("\n")
        if not any(text in known for known in known_errors + errors):
            where = f" (line {line})" if line > 0 else ""
            errors.append(f"Script error {when(error['control'])}{where}, correct the code there: {text}")

    overflow = phone["overflow"]
    if overflow:
        errors.append(
            f"Sideways overflow of {int(overflow['pixels'])} pixels at 390 pixels of width {when(overflow['control'])}, "
            f"because of {_plain(overflow['element'])}: "
            "let it wrap or shrink, or scroll in a container of its own (.table-wrap, .svg-wrap)."
        )

    labels = sorted((round(float(size), 1), _plain(words)) for size, words in phone["sizes"])
    small = [size for size, _ in labels if size < MIN_LABEL_PIXELS]
    if small:
        warnings.append(
            f"{len(small)} of {len(labels)} SVG labels are under {MIN_LABEL_PIXELS} pixels at 390 pixels of width, "
            f"the smallest {small[0]} ('{labels[0][1]}'): draw on a canvas up to 340 units wide with labels of "
            "12 units or more, and show it no smaller than that (min-width in pixels)."
        )

    cut = phone["cut"] or desktop["cut"]
    if cut:
        warnings.append(
            f"The SVG label '{_plain(cut['words'])}' is cut at the edge of its drawing {when(cut['control'])}: "
            "move it inwards or enlarge the canvas (viewBox)."
        )

    first = None if desktop["first"] is None else round(desktop["first"])
    if first is None or first > DESKTOP_HEIGHT:
        problem = "No control is visible when the page opens" if first is None else (
            f"The first control ends at {first} pixels, below the first 1280x{DESKTOP_HEIGHT} screen"
        )
        warnings.append(f"{problem}: put the main figure right after the two opening sentences, its controls above the drawing.")

    works: dict[str, bool] = {}
    for name, changed in phone["controls"] + desktop["controls"]:
        works[_plain(name)] = bool(changed) or works.get(_plain(name), False)
    silent = [name for name, changed in works.items() if not changed]
    if silent:
        names = ", ".join(f"'{name}'" for name in silent[:6]) + (f" and {len(silent) - 6} more" if len(silent) > 6 else "")
        warnings.append(f"Control(s) that change nothing when used: {names}. Make each one show its effect at once, or remove it.")

    broken = {_plain(entry["word"]): entry["control"] for entry in desktop["broken"] + phone["broken"]}
    if broken:
        parser = ExplainerHTMLParser()
        parser.feed(html_text)
        parser.close()
        written = " ".join(parser.visible_text_chunks)
        for word, control in broken.items():
            if not re.search(rf"\b{re.escape(word)}\b", written):
                warnings.append(f"'{word}' appears in the text {when(control)}: correct the formula or the limits of the input.")

    return errors, warnings, {
        "overflow_at_390": int(overflow["pixels"]) if overflow else 0,
        "svg_labels": len(labels),
        "svg_labels_under_11": len(small),
        "smallest_svg_label": labels[0][0] if labels else None,
        "cut_svg_label": _plain(cut["words"]) if cut else None,
        "first_control_bottom": first,
        "controls_used": len(works),
        "controls_without_effect": silent,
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
    try:
        errors, warnings, measures = _page_findings(_open_page(html_text), html_text, result["errors"])
    except (PageNotOpened, LookupError, TypeError, ValueError, ArithmeticError, RecursionError) as exc:
        reason = str(exc) if isinstance(exc, PageNotOpened) else f"its answer cannot be read, {exc!r}"
        errors, measures = [], None
        warnings = [
            f"The page was not opened in a browser ({reason}), so its scripts, controls and layout are unchecked. "
            "Remove the cause and validate again: CHROME_PATH can name the browser to start."
        ]
    result["errors"] += errors
    result["warnings"] += warnings
    result["ok"] = not result["errors"]
    result["stats"]["browser"] = measures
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
