# MXplain

Explains a concept, a bug fix, a codebase, a paper or a process as one HTML page. The page opens offline, has a figure the reader can operate, and every claim in it has been checked against its source.

## Use

Ask in your own words. The page is written in the language of the request.

| Ask | What it does |
|---|---|
| "Explain how attention works as an interactive page" | Finds the primary source, collects the facts and builds the page |
| "Explain this paper" with a PDF or a link | Reads the whole document and explains it in the order that is easiest to follow, with the limits the authors state |
| "Explain what this fix changed and why it broke" | Follows one real case through the code, with `file:line` references, then builds the page |
| "Check the numbers in this explainer" | Goes back to the sources, recomputes the numbers, corrects the page or lists the corrections |

A page has three parts: the point in two sentences with the figure beside it, a worked example with small real numbers, and how the thing really works, with a comparison table. It ends with the sources and the outcome of the check. It has a light and a dark theme, works from the keyboard and on a phone, and respects reduced motion.

## Install

**Claude Code**

```sh
claude plugin marketplace add acaprino/mxplain
claude plugin install mxplain@mxplain
```

**Codex**

```sh
codex plugin marketplace add acaprino/mxplain
codex plugin add mxplain@mxplain
```

**Gemini CLI**, which reads `skills/` directly

```sh
gemini extensions install https://github.com/acaprino/mxplain
```

**Antigravity**

```sh
agy plugin install <path-to-mxplain>/mxplain/adapters/antigravity
```

**Mukade:** Sync, **Add plugin**, `https://github.com/acaprino/mxplain`, or choose `mxplain.mp` on your computer.

**OpenCode, Pi, Hermes and VS Code Copilot:** follow `mxplain/adapters/<host>/INSTALL.md`.

Python 3 builds and checks the page. If Chrome, Edge or Chromium is installed, the check also opens the page at phone and desktop width and tries its controls. With Node.js it also checks the syntax of the scripts. Set `CHROME_PATH` to choose another browser of that family.

## What is inside

| Skill | What it does |
|---|---|
| [`mxplain`](skills/mxplain/SKILL.md) | Collects the facts, writes the content, builds the page |
| [`mxplain-codebase`](skills/mxplain-codebase/SKILL.md) | Collects the facts when the subject is code |
| [`mxplain-verify`](skills/mxplain-verify/SKILL.md) | Checks every claim and corrects the page |

- `skills/mxplain/scripts/build_page.py` puts the frame (`shell.html`) around the content and checks the page.
- `skills/mxplain/scripts/validate_explainer.py` is the check alone.
- [`examples/transformer-attention.html`](examples/transformer-attention.html) is a finished page, in Italian.

In the packaged plugin a page counts as finished only after the claim check. The coordinator keeps the path and the SHA-256 of the file it checked, and asks for the check again if the file changes.

### A moving scene

When motion in space is what must be understood, a page can also hold a scene made with [Visualize](https://github.com/Aaryan1524/Visualize), a separate project. The scene opens with a button, starts paused and works offline. A reader who has asked for reduced motion sees the figure alone. `skills/mxplain/scripts/visualize_venturi.mjs` builds one example, a Venturi atomizer, from [this revision](https://github.com/Aaryan1524/Visualize/tree/688a8640815cfe7de3264bc7b822ca398dfc6089) of Visualize.

## Change and release

`skills/` holds the method and the scripts. `mxplain.mp` is the [Mukade](https://github.com/acaprino/mukade) project that packages them for every host. The folder `mxplain/`, the two `marketplace.json` files and `releases/` are generated at each release: do not edit them by hand.

1. Change `skills/`, commit and push.
2. Unpack `mxplain.mp`, write that commit in its `sources.json` and `native-sources.json` and in the `native-sources.json` of this folder, then rebuild. `--fetch` reads the source from GitHub at the new commit. Leave it out when only capabilities or routing cases change. `--output <new file>` makes a trial that leaves the store as it is.

   ```sh
   python tools/build_mxplain.py --mukade-repo /path/to/mukade --draft <unpacked project> --fetch --step patch
   ```

3. Merge to `main` without squashing, so that the source commit stays reachable. The [release workflow](.github/workflows/release.yml) checks the project, runs the tests, regenerates the store files and publishes the release.

## Tests

```sh
python -m pytest -q tests
```

To include the packaged catalog and the routing of every host, unpack the project and set two variables. `MURO_ROOT` is the absolute path of `factory/` in a Mukade checkout.

```sh
PYTHONPATH="$MURO_ROOT" python -m mukade project unpack mxplain.mp --out "$MURO_PROJECT"
MURO_ROOT="$MURO_ROOT" MURO_PROJECT="$MURO_PROJECT" python -m pytest -q tests
```

To test the Venturi model on all 810 settings, set `MXPLAIN_VISUALIZE_HOME` to a checkout of Visualize at the revision above, with `esbuild@0.28.2` and `three@0.187.0` installed, and run `node --test tests/visualize_venturi.test.mjs` with Node.js 24.

[AGENTS.md](AGENTS.md) explains how to replay the routing in the store lab.

## License

MIT, see [`LICENSE`](LICENSE).
