# MXplain

Verified, technical-minimalist interactive HTML explainers packaged as a [Muro](https://github.com/acaprino/muro) project (`.mp`), ready to install on **Claude Code**, **Codex**, **Gemini CLI**, **Antigravity**, and other Muro-supported hosts.

Turns **any bug fix, code change, codebase mechanism, concept, paper, or technical process** into a single, offline-ready, **technical-minimalist interactive HTML explainer** — with upfront feature/impact context, Feynman progressive depth, ADHD-friendly rhythm, operable inline SVG/Canvas visuals, X-vs-Y comparisons, natural de-AI prose, and a mandatory claim-by-claim anti-hallucination gate.

## Install

### Claude Code

```sh
claude plugin marketplace add acaprino/mxplain
claude plugin install mxplain@mxplain
```

*(For a local checkout: `claude plugin marketplace add <path-to-mxplain>` + `claude plugin install mxplain@mxplain`, or one session via `claude --plugin-dir <path-to-mxplain>/mxplain/adapters/claude-code`.)*

### Codex

```sh
codex plugin marketplace add acaprino/mxplain
codex plugin add mxplain@mxplain
```

*(For a local checkout: `codex plugin marketplace add <path-to-mxplain>` + `codex plugin add mxplain@mxplain`.)*

### Gemini CLI

Uses `gemini-extension.json` and root `skills/` auto-discovery:

```sh
gemini extensions install https://github.com/acaprino/mxplain
```

*(Or link a local clone: `gemini extensions link <path-to-mxplain>`.)*

### Antigravity (`agy` / `~/.gemini/config`)

```sh
agy plugin install <path-to-mxplain>/mxplain/adapters/antigravity
```

### Muro Desktop & Other Harnesses

- **Muro desktop:** **Sync -> Add plugin** -> `https://github.com/acaprino/mxplain` (or choose `mxplain.mp` locally).
- **OpenCode, Pi, Hermes, VS Code Copilot:** follow `mxplain/adapters/<harness>/INSTALL.md` or run `muro project extract mxplain.mp --harness <harness> --out <dir>`.

## Animated explanations in 0.1.5

Ask for an animation when the reader needs to see a change over time or explore how one control affects another. For example, “Create an offline explainer of a Venturi atomizer. Let me change the pump speed and nozzle width and see when liquid starts to lift.” A static comparison or code trace can use the native SVG or Canvas visual.

The reader opens the optional Visualize player with a button. It runs inside the same HTML file, starts paused, and works offline. With reduced motion enabled, the reader gets the native visual and the player stays unloaded. The supported Venturi build uses the unrounded pressure to decide whether liquid lifts. At 48% pump speed and a 0.7 mm nozzle it shows `No lift`. [Visualize source at the supported revision](https://github.com/Aaryan1524/Visualize/tree/688a8640815cfe7de3264bc7b822ca398dfc6089)

The coordinator requires a final `explainer-verify` step for every generated page. The audit records the HTML path and SHA-256. Missing evidence, an untested required check, or a `NEEDS SOURCE` verdict keeps the audit open. Correct the page or supply the source and retry that step. An embedded player also requires a passing offline browser check.

## What Is Inside

`mxplain.mp` contains the pinned MXplain skill sources, the coordinator, the routing cases and the installable adapters. The store workflow publishes the adapters and both marketplace manifests from that archive. The GitHub release includes the project file, a ZIP of the extracted plugin and a SHA-256 checksum for each download. [Release workflow](.github/workflows/release.yml) · [Download MXplain 0.1.6](https://github.com/acaprino/mxplain/releases/tag/mxplain-v0.1.6)

| Capability | Discovery Entry | Purpose |
| :--- | :--- | :--- |
| **`html-explainer`** | `mxplain-explain` | Turns concepts, papers, articles, PDFs, processes, or codebase traces into verified single-file interactive HTML + natural prose + `validate_explainer.py` check |
| **`codebase-explainer`** | `mxplain-codebase` | Traces bug fixes, diffs, modules, and repositories hop by hop with verified `file:line` citations, verbatim snippets, and failure edges |
| **`explainer-verify`** | `mxplain-verify` | Claim-by-claim anti-hallucination quality gate auditing facts, formulas, interactive JS math parity, analogies, and code references |

- **Offline Guide:** [`mxplain/GUIDE.html`](mxplain/GUIDE.html)
- **Live Example:** [`examples/transformer-attention.html`](examples/transformer-attention.html) (Transformer Scaled Dot-Product & Multi-Head Attention, in Italian)
- **Gemini CLI Extension:** [`gemini-extension.json`](gemini-extension.json) + [`skills/`](skills/)

## Design Invariants

1. **Context First + 3-Layer Feynman Ladder:** `01 Context, Impact & 2-Line Core` -> `02 Concrete Example + Analogy (with breakdown limit)` -> `03 Real Mechanism + Operable Visual + X-vs-Y Table`.
2. **Editorial SVG Craft (Zero Mermaid Slop):** Hand-crafted inline SVGs on a 4px grid (`<= 9` nodes, `1–2` focal accents, rounded orthogonal connectors, **Architecture Delta** `Before · Changes · After`, and `<title>`/`<desc>` Accessible SVG contract).
3. **ADHD-Friendly Rhythm:** Concrete example before abstract theory, paragraphs capped at `<= 75` words, visible groups `<= 5` items, collapsible `<details>` for prerequisites and deep math, sticky progress bar and jump links.
4. **Fixed Technical Minimalist UI:** Full-width responsive shell with a sticky vertical sidebar on desktop (compact horizontal bar on mobile), light/dark toggle, WCAG AA contrast, zero external CDNs or fonts, `tabular-nums`, `:focus-visible`, and `prefers-reduced-motion`.
5. **Zero Unverified Claims + Natural Prose:** Mandatory `explainer-verify` audit followed by the de-AI natural prose pass (`prose-humanize.md`) and `validate_explainer.py`.
6. **Output Language Matches the Prompt:** Skill instructions stay in English; generated HTML pages match the user's language.

## Changing & Releasing MXplain

Open `mxplain.mp` in Mukade. Rebuild the archive with the pinned Mukade factory whenever the capabilities, validator, workflow checks, or Visualize helpers change. The builder includes the audit checks in each adapter.

```sh
python tools/build_mxplain.py --mukade-repo /path/to/mukade --step patch
```

Use `--draft <unpacked-project>` to include edits to the archive's capabilities or routing cases. For a trial build, pass `--output` with a fresh path. This leaves the store files unchanged.

The default build updates both `mxplain.mp` and the version in `gemini-extension.json`. To publish, verify the build and push both files together to `main`. GitHub Actions runs the store tests, refreshes the generated files, tags the release and uploads the assets.

## Verification & Tests

Run the Python regressions and the example validator with Python 3 and Node.js available.

```sh
python -m pytest -q tests
python skills/mxplain/scripts/validate_explainer.py examples/transformer-attention.html
```

To include the packaged catalog and cross-host routing tests, set `MURO_ROOT` to the absolute path of `factory/` in that Mukade checkout and `MURO_PROJECT` to the unpacked project. For example, in a POSIX shell run

```sh
PYTHONPATH="$MURO_ROOT" python -m muro project unpack mxplain.mp --out "$MURO_PROJECT"
MURO_ROOT="$MURO_ROOT" MURO_PROJECT="$MURO_PROJECT" python -m pytest -q tests
```

For the full Venturi model test, set `MXPLAIN_VISUALIZE_HOME` to the pinned Visualize checkout with `esbuild@0.28.2` and `three@0.187.0` resolvable from it. Run `node --test tests/visualize_venturi.test.mjs` with Node.js 24 to check all 810 pump and nozzle settings.

For a finished page with an embedded player, install Python Playwright and Chrome or Chromium, then run `python skills/mxplain/scripts/check_visualize.py explainer.html`. The check exercises keyboard controls, offline playback and reduced motion at desktop and mobile widths. Set `CHROME_PATH` to select a browser executable.

## Store lab

For each new version, the [release workflow](.github/workflows/release.yml) checks
the project, rebuilds from packaged inputs, replays the carried plugin and runs the
store tests before publication. The [local procedure](AGENTS.md) explains how to
inspect missing intents and ambiguous alternatives. Replay uses declared answers.
Evaluate model routing and activation separately.
