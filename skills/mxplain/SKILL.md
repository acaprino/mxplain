---
name: mxplain
description: >-
  Explain a concept, bug fix, code change, paper, article, PDF or process as one
  offline HTML page, with a figure the reader can operate and every claim checked
  against its source. Use whenever the user asks to explain, break down or
  understand a topic, a document or a change. For code, diffs and repositories
  `mxplain-codebase` collects the facts first; to check a page that already exists
  use `mxplain-verify`. Not for short answers in chat, slides or prose edits.
license: MIT
compatibility: >-
  Works on any Agent Skills host. Python 3 builds and checks the page. If Chrome,
  Edge or Chromium is installed the check also opens it and tries its controls; with
  Node.js it also checks the syntax of the scripts.
metadata:
  plugin: mxplain
---

# Explain something as a page

The result is one HTML file that opens offline. Its reader gets the point in half a minute and understands the subject in about ten. Write everything visible in the language of the user's request.

## 1. Collect the facts

Read the source before you plan the page.

| The user gives | Collect |
|---|---|
| Code, a diff, a bug, a repository | Follow [mxplain-codebase](../mxplain-codebase/SKILL.md) and come back here with its list |
| A document | Read all of it, not only the abstract: the problem, the method, the results with their numbers, baselines and data, the limits the authors state |
| A concept | The definition in its primary source (paper, RFC, official documentation) and the conditions under which it holds |
| A process or a decision | Who takes part, the states, what moves one to the next, and what happens on a timeout, a refusal or a retry. For a decision, the real options and the criteria |

Keep a numbered list in your notes, one fact per line, with where it comes from (`file:line`, section, table, URL, calculation) and how certain the source is. The page takes its content only from this list. What you could not confirm stays off the page, or stays on it marked as not verified. Never fill a gap from memory.

Then decide the one question the page answers, the small real case that shows the answer, and what the reader will change in the figure.

## 2. Write the content

Read [writing.md](references/writing.md), [figures.md](references/figures.md) and [page.md](references/page.md) before the first line. Write the content file once, as final text, with the name the user asked for or `<topic>-explainer.html` in the workspace.

## 3. Build and check

Run this from the folder of this skill, or with the full path of the script:

```bash
python scripts/build_page.py <file.html>
```

It puts the frame around the content, in the same file, and checks the page. Fix every `ERROR`. Fix each `WARN`, or know why the page is right as it is. After any change run the same command again.

## 4. Check the claims

Never skip this step. Follow [mxplain-verify](../mxplain-verify/SKILL.md) on the finished file. It corrects the page, fills in its verification block and builds it again.

## 5. Deliver

Give the path of the file. Say in one line what the reader can operate, then the outcome of the check: what was corrected, what could not be verified, and any part of the check that did not run.

## A moving scene, only when a drawing is not enough

When motion in space is what must be understood, a scene made with [Visualize](https://github.com/Aaryan1524/Visualize) can be added next to the figure. Put `<!-- mxplain-visualize:demo -->` where it goes, after the figure in the mechanism section, then:

```bash
python scripts/embed_visualize.py <page.html> <player.html> <output.html> --title "..." --open-label "..." --close-label "..."
python scripts/check_visualize.py <output.html>
```

The figure stays, and must explain the mechanism alone: a reader who has asked for reduced motion sees only that. Compare the states of the scene with your own calculation. If the tools are missing, use the figure. If the user asked for Visualize by name and it cannot be had, ask before using anything else.
