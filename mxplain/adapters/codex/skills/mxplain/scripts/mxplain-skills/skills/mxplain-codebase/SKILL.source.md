---
name: mxplain-codebase
description: >-
  Explain a bug fix, pull request, diff, module, execution flow or whole
  repository as a verified interactive HTML page. Follows one real case through
  the code with exact `file:line` references, then `mxplain` builds the page and
  `mxplain-verify` checks it. Use whenever the user asks how code works, what a
  change did or why something broke. Not for fixing or reviewing code.
license: MIT
compatibility: >-
  Companion of `mxplain` and `mxplain-verify`. Needs read access to the repository.
metadata:
  plugin: mxplain
---

# Explain code as a page

Everything the page says about the code is something you read in the code.

## 1. Choose what to explain

- **A change** (bug fix, commit, pull request): start from what the user of the product saw. Read the diff, then find the symptom, the cause, the fix, and every other caller of the code that changed.
- **One mechanism** (a screen, a feature, an integration): start from the action or call that sets it off and follow it to the final state or output.
- **A whole system**: its entry points, its three to six real parts, where data is kept, and one request followed from end to end.

Take the narrowest one that answers the request, and say which you took. Ask one short question first only if two readings would lead to very different pages.

## 2. Follow one real case

Pick one small concrete input: a request, a command, a row, the input that failed. Follow it through the files and open each one, because a name like `cache.py` does not tell what the file does. Skip generated folders and lockfiles. At each step note:

- what happens, in plain words
- `path/file.ext:42-61` and the exact symbol
- the value that comes in and the value that goes out
- what it changes: database, cache, file, network
- what happens when it fails

Follow at least one failure to its end. When a test or a harmless command can show a value, run it: an observed value is worth more than a deduced one.

- Copy each snippet exactly, at most 15 lines, with its `file:line`. Mark a cut with `...` in a comment.
- Give a reason only if a comment, a commit or a decision record states it. Otherwise say what the code does, and that the reason is not recorded.

## 3. Hand the facts over

Go on with step 2 of [mxplain](../mxplain/SKILL.md). The case you followed is the material of the page:

- **Context block:** the feature it touches, the cause or the problem solved, what the change covers and what it leaves alone.
- **Worked example:** the same case with its real values. For a fix, the wrong result before and the right one after.
- **Figure:** a stepper along the path, with the value and the `file:line` at each step and the failing branch. When a change moved connections between parts, two states of one drawing.
- **Table:** before and after, or two alternatives that both exist in the code.
- **Closed details:** the other callers, the guards, how to try it by hand.
