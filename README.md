# mxplain

Portable multi-platform AI agent plugin for verified, technical-minimalist interactive HTML explainers.

Turns **any bug fix, code change, codebase mechanism, concept, paper, or technical process** into a single, offline-ready, **technical-minimalist interactive HTML explainer** — tailored for vibecoding with upfront feature/impact context, Feynman progressive depth, ADHD-friendly rhythm, operable diagrams, X-vs-Y comparisons, and a mandatory claim-by-claim anti-hallucination gate.

## What Is Inside

| Component | Path | Purpose |
| :--- | :--- | :--- |
| **Core Explainer** | [`skills/mxplain/SKILL.md`](skills/mxplain/SKILL.md) | Explains concepts, papers, articles, PDFs, and processes as verified single-file interactive HTML |
| **Codebase Explainer** | [`skills/mxplain-codebase/SKILL.md`](skills/mxplain-codebase/SKILL.md) | Traces real repositories and execution paths with verified `file:line` citations and interactive steppers |
| **Anti-Hallucination Gate** | [`skills/mxplain-verify/SKILL.md`](skills/mxplain-verify/SKILL.md) | Audits every factual claim, formula, JS simulation, and code quote against primary sources; fixes or cuts errors |
| **HTML Validator** | [`skills/mxplain/scripts/validate_explainer.py`](skills/mxplain/scripts/validate_explainer.py) | Zero-dependency Python check for self-containment, ADHD chunking, a11y, layers, and inline JS syntax |
| **Live Example** | [`examples/transformer-attention.html`](examples/transformer-attention.html) | Interactive showcase explaining Transformer Scaled Dot-Product & Multi-Head Attention (in Italian) |

## Design Invariants

1. **Context First + 3-Layer Feynman Ladder:** `01 Context, Impact & 2-Line Core` (impacted feature, root cause / problem, blast radius) -> `02 Concrete Example + Analogy (with breakdown limit)` -> `03 Real Mechanism + Operable Visual + X-vs-Y Table`.
2. **Editorial SVG Craft (Zero Mermaid Slop):** Hand-crafted inline SVGs on a 4px grid (`<= 9` nodes, `1–2` focal accents, rounded orthogonal connectors, **Architecture Delta** `Before · Changes · After` for refactors/bug fixes, and `<title>`/`<desc>` Accessible SVG contract — principles adapted from `cathrynlavery/diagram-design`, MIT).
3. **ADHD-Friendly Rhythm:** Concrete example *before* abstract theory, paragraphs capped at <= 75 words, visible groups <= 5 items, collapsible `<details>` for prerequisites and deep math, sticky progress bar and jump links.
4. **Fixed Technical Minimalist UI:** Clean interactive-docs aesthetic, light/dark toggle, WCAG AA contrast, zero external CDNs or fonts, `tabular-nums`, keyboard `:focus-visible`, and `prefers-reduced-motion`.
5. **Zero Unverified Claims + Natural Prose:** Every explainer passes through `mxplain-verify` (claim-by-claim audit) followed by a de-AI natural prose pass (`skills/mxplain/references/prose-humanize.md`, inspired by `acaprino/text-humanizer`) that removes robotic phrasing while keeping ADHD scannability and 100% factual fidelity.
6. **Output Language Matches the Prompt:** Skill instructions are in English for cross-model reliability; generated HTML pages match the language the user writes in.

## Installation

Install or clone this repository into a folder named `mxplain` so host plugin discovery matches the manifest name.

### Antigravity
Install directly with the Antigravity CLI (recommended — stages cleanly without dev files):

```bash
agy plugin install /path/to/mxplain
```

Or link/copy manually into `~/.gemini/config/plugins/mxplain`:

```bash
# macOS / Linux
ln -s /path/to/mxplain ~/.gemini/config/plugins/mxplain
```

```powershell
# Windows PowerShell
New-Item -ItemType SymbolicLink -Path "$env:USERPROFILE\.gemini\config\plugins\mxplain" -Target "<path-to-mxplain>"
```

*(Note: `commands/*.md` exposes slash commands for Claude Code; Antigravity activates `mxplain`, `mxplain-codebase`, and `mxplain-verify` via progressive skill discovery.)*

### Claude Code
Install as a local plugin or marketplace entry (uses `.claude-plugin/plugin.json`, `skills/`, and `commands/`):

```bash
claude --plugin-dir /path/to/mxplain
```

Slash commands exposed in Claude Code:
- `/mxplain:explain <topic, URL, or file>`
- `/mxplain:codebase <repo path or mechanism>`
- `/mxplain:verify <explainer.html> [source]`

### Gemini CLI
Uses `gemini-extension.json` + Agent Skills auto-discovery:

```bash
gemini extensions link /path/to/mxplain
```

### Codex / Cursor / OpenCode / Any `agentskills.io` Host
Copy or symlink the three skill directories into `.agents/skills/` (project) or `~/.agents/skills/` (global):

```bash
cp -r /path/to/mxplain/skills/* ~/.agents/skills/
```

## Verification & Tests

Run the unit test suite and plugin validator (Python 3 standard library only; Node.js optional for JS syntax checks):

```bash
python -m unittest discover -s tests -v
python scripts/validate_plugin.py .
python skills/mxplain/scripts/validate_explainer.py examples/transformer-attention.html
```
