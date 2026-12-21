"""Exercise embedded Studio controls in Chrome with networking disabled."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import runpy
import shutil
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.sync_api import Browser, Locator, Page, Route


PLAYER = "section[data-mxplain-visualize]"
TOGGLE = "[data-visualize-toggle]"
FRAME = "iframe[data-mxplain-visualize]"
FALLBACK = "[data-layer=mechanism] svg:not([aria-hidden=true]), [data-layer=mechanism] canvas"
VIEWPORTS = ((1280, 800), (390, 844))
TIMEOUT = 6_000


def _chrome() -> str | None:
    if configured := os.environ.get("CHROME_PATH"):
        return configured
    for binary in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        if path := shutil.which(binary):
            return path
    for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        directory = os.environ.get(variable)
        if directory:
            candidate = Path(directory) / "Google/Chrome/Application/chrome.exe"
            if candidate.is_file():
                return str(candidate)
    candidate = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    return str(candidate) if candidate.is_file() else None


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def _press(button: Locator) -> None:
    button.focus(timeout=TIMEOUT)
    button.press("Enter", timeout=TIMEOUT)


def _exercise_player(player: Locator) -> None:
    toggle = player.locator(TOGGLE)
    _require(toggle.get_attribute("aria-expanded") == "false", "Player must start closed.")
    _require(player.locator(FRAME).count() == 0, "Player was mounted before user activation.")
    _press(toggle)
    embedded = player.locator(FRAME)
    handle = embedded.element_handle(timeout=TIMEOUT)
    frame = handle.content_frame() if handle else None
    if frame is None:
        raise RuntimeError("The activated player has no browser frame.")
    frame.wait_for_function("() => typeof window.__studio?.state === 'function'", timeout=TIMEOUT)
    location = frame.evaluate("() => ({href: location.href, origin: self.origin})")
    _require(location == {"href": "about:srcdoc", "origin": "null"}, f"Unexpected player document: {location}")
    _require(toggle.get_attribute("aria-expanded") == "true", "Player did not expose its open state.")
    initial = frame.evaluate("() => window.__studio.state()")
    _require(not initial["playing"], "Player started playback automatically.")
    diagnostics = frame.evaluate("() => window.__studio.diagnostics()")
    _require(bool(diagnostics.get("registeredIds")), "The player engine did not register any scene objects.")

    _press(frame.locator("#sd-next"))
    frame.wait_for_function("step => window.__studio.state().step === step", arg=initial["step"] + 1, timeout=TIMEOUT)
    _press(frame.locator("#sd-prev"))
    frame.wait_for_function("step => window.__studio.state().step === step", arg=initial["step"], timeout=TIMEOUT)
    _press(frame.locator("#sd-play"))
    frame.wait_for_function("() => window.__studio.state().playing", timeout=TIMEOUT)
    _press(frame.locator("#sd-play"))
    frame.wait_for_function("() => !window.__studio.state().playing", timeout=TIMEOUT)

    diagnostics = frame.evaluate("() => window.__studio.diagnostics()")
    _require(not diagnostics.get("runtimeIssues"), f"Player runtime errors: {diagnostics.get('runtimeIssues')}")
    _require(not diagnostics.get("compileErrors"), f"Player callback errors: {diagnostics.get('compileErrors')}")
    external = frame.evaluate("""() => performance.getEntriesByType('resource')
      .map(entry => entry.name).filter(url => !/^(data:|blob:|about:)/i.test(url))""")
    _require(not external, f"Player requested non-inline resources: {external}")
    _press(toggle)
    embedded.wait_for(state="detached", timeout=TIMEOUT)
    _require(toggle.get_attribute("aria-expanded") == "false", "Player did not expose its closed state.")
    _require(toggle.evaluate("node => node === document.activeElement"), "Player lost toggle focus on close.")


def _exercise_page(page: Page, expected_players: int) -> None:
    players = page.locator(PLAYER)
    _require(players.count() == expected_players, "Every player must use the MXplain on-demand wrapper.")
    for player in players.all():
        _exercise_player(player)
    for player in players.all():
        _press(player.locator(TOGGLE))
        player.locator(FRAME).wait_for(state="attached", timeout=TIMEOUT)
    page.emulate_media(reduced_motion="reduce")
    page.locator(FRAME).first.wait_for(state="detached", timeout=TIMEOUT)
    _require(page.locator(FRAME).count() == 0, "Reduced motion left an active player mounted.")
    _require(all(not button.is_visible() for button in page.locator(TOGGLE).all()),
             "Reduced motion left a player launcher visible.")
    _require(any(node.is_visible() for node in page.locator(FALLBACK).all()),
             "The MXplain native visual must remain available with reduced motion.")
    page.reload(wait_until="load", timeout=TIMEOUT)
    _require(page.locator(FRAME).count() == 0, "Reduced motion mounted a player on initial load.")
    _require(all(not button.is_visible() for button in page.locator(TOGGLE).all()),
             "Reduced motion exposed a player launcher on initial load.")


def _check_viewport(browser: Browser, html: bytes, width: int, height: int, expected_players: int) -> None:
    # Serve this one document from memory, including the reduced-motion reload.
    # No local file access, server, or external subresources are needed.
    url = "https://mxplain.invalid/explainer.html"
    context = browser.new_context(offline=True, viewport={"width": width, "height": height})
    issues: list[str] = []

    def block_network(route: Route) -> None:
        request = route.request
        if (request.url == url and request.method == "GET" and request.is_navigation_request()
                and request.frame == page.main_frame):
            route.fulfill(status=200, content_type="text/html; charset=utf-8", body=html,
                          headers={"Content-Security-Policy": "worker-src 'none'"})
            return
        issues.append(f"Network request: {route.request.url}")
        route.abort()

    try:
        page = context.new_page()
        context.route(re.compile(r"^https?://", re.IGNORECASE), block_network)
        page.on("pageerror", lambda error: issues.append(str(error)))
        page.on("console", lambda message: issues.append(message.text) if message.type == "error" else None)
        page.goto(url, wait_until="load", timeout=TIMEOUT)
        _exercise_page(page, expected_players)
        _require(not issues, f"Browser errors at {width}px: {'; '.join(issues)}")
    finally:
        context.close()


def check_file(path: Path, chrome: str | None = None) -> dict[str, object]:
    """Verify offline operation, keyboard navigation, and reduced-motion behavior."""
    validator = Path(__file__).with_name("validate_explainer.py")
    validate_file = runpy.run_path(str(validator))["validate_file"]
    report = validate_file(path)
    if not report["ok"]:
        raise RuntimeError("Structural validation failed: " + "; ".join(report["errors"]))
    count = report["stats"]["embedded_players"]
    _require(count > 0 and count == report["stats"]["visualize_players"],
             "The browser audit requires MXplain-wrapped Studio players.")
    try:
        from playwright.sync_api import Error as BrowserError, sync_playwright
    except ImportError as exc:
        raise RuntimeError("Install Playwright and Chrome to audit an embedded Studio player.") from exc

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=chrome or _chrome(),
                args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
            )
            try:
                html = path.read_bytes()
                for width, height in VIEWPORTS:
                    _check_viewport(browser, html, width, height, count)
            finally:
                browser.close()
    except BrowserError as exc:
        raise RuntimeError(f"Chrome player audit failed: {exc}") from exc
    return {"players": count, "widths": [width for width, _ in VIEWPORTS], "reduced_motion": True}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("explainer", type=Path)
    parser.add_argument("--chrome")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(check_file(args.explainer, args.chrome)))
    except (OSError, RuntimeError) as exc:
        parser.exit(1, f"MXplain: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
