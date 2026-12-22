"""Insert a self-contained Studio player at an explicit MXplain HTML slot."""

from __future__ import annotations

import argparse
import html
from pathlib import Path
import re

from validate_explainer import EMBEDDED_PLAYER_CSP, validate_html


WRAPPER_SCRIPT = """<script>
(() => {
  const section = document.currentScript.previousElementSibling;
  const button = section.querySelector('[data-visualize-toggle]');
  const panel = section.querySelector('[data-visualize-panel]');
  const template = section.querySelector('template');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');

  function close() {
    panel.replaceChildren();
    button.setAttribute('aria-expanded', 'false');
    button.textContent = button.dataset.openLabel;
  }

  function respectMotion() {
    if (motion.matches) {
      const restoreFocus = section.contains(document.activeElement);
      close();
      if (restoreFocus) section.focus();
    }
    button.hidden = motion.matches;
  }

  button.addEventListener('click', () => {
    if (motion.matches) return;
    if (panel.firstElementChild) {
      close();
      return;
    }
    panel.append(template.content.cloneNode(true));
    button.setAttribute('aria-expanded', 'true');
    button.textContent = button.dataset.closeLabel;
  });
  motion.addEventListener('change', respectMotion);
  respectMotion();
})();
</script>"""


def embed_player(
    document: str,
    player: str,
    *,
    slot: str,
    title: str,
    open_label: str,
    close_label: str,
) -> str:
    """Return the explainer with a sandboxed player and keep its native visual."""
    if re.fullmatch(r"[a-z][a-z0-9-]*", slot) is None:
        raise ValueError("The slot must be a lowercase HTML id fragment.")
    if any(not label.strip() for label in (title, open_label, close_label)):
        raise ValueError("The player title and both button labels are required.")
    marker = f"<!-- mxplain-visualize:{slot} -->"
    if document.count(marker) != 1:
        raise ValueError(f"Expected exactly one {marker} in the explainer.")

    heads = list(re.finditer(r"<head(?:\s[^>]*)?>", player, re.IGNORECASE))
    if len(heads) != 1:
        raise ValueError("The Studio player must have exactly one explicit HTML head.")
    insert_at = heads[0].end()
    policy = (
        '<meta http-equiv="Content-Security-Policy" '
        f'content="{html.escape(EMBEDDED_PLAYER_CSP)}">'
    )
    source = html.escape(player[:insert_at] + policy + player[insert_at:])
    player_title, opening, closing = map(html.escape, (title, open_label, close_label))
    panel = f"mxplain-visualize-{slot}"
    section = f"""<section data-mxplain-visualize tabindex="-1" aria-label="{player_title}">
  <button type="button" data-visualize-toggle hidden aria-expanded="false"
          aria-controls="{panel}" data-open-label="{opening}" data-close-label="{closing}">{opening}</button>
  <div id="{panel}" data-visualize-panel></div>
  <template>
    <iframe data-mxplain-visualize sandbox="allow-scripts" title="{player_title}"
            style="width: 100%; height: min(74vh, 680px); min-height: 420px; border: 0"
            srcdoc="{source}"></iframe>
  </template>
</section>
{WRAPPER_SCRIPT}"""
    return document.replace(marker, section)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("explainer", type=Path)
    parser.add_argument("player", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--slot", default="demo")
    parser.add_argument("--title", required=True)
    parser.add_argument("--open-label", required=True)
    parser.add_argument("--close-label", required=True)
    args = parser.parse_args(argv)
    try:
        if args.output.resolve() in {args.explainer.resolve(), args.player.resolve()}:
            raise ValueError("Choose a separate output path for the assembled explainer.")
        original = args.explainer.read_text(encoding="utf-8-sig")
        original_players = validate_html(original, check_js=False)["stats"]["visualize_players"]
        document = embed_player(
            original,
            args.player.read_text(encoding="utf-8-sig"),
            slot=args.slot,
            title=args.title,
            open_label=args.open_label,
            close_label=args.close_label,
        )
        result = validate_html(document)
        if not result["ok"]:
            raise ValueError("\n".join(result["errors"]))
        if result["stats"]["visualize_players"] != original_players + 1:
            raise ValueError("The slot must insert a Visualize iframe in the explainer's HTML markup.")
        args.output.write_text(document, encoding="utf-8", newline="\n")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"MXplain: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
