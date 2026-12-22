---
name: mxplain-verify
description: >-
  Check every claim of an HTML explainer against its source, the real code or a
  calculation of its own, then correct or remove what does not hold. Finds
  invented numbers, wrong formulas, figures that compute something else, misquoted
  code, and analogies told as facts. Use after building a page with `mxplain` or
  `mxplain-codebase`, or when the user asks to fact-check an existing explainer.
license: MIT
compatibility: >-
  Works alone or as the last step of `mxplain`. Python 3 recomputes the numbers and
  checks the page again.
metadata:
  plugin: mxplain
---

# Check the claims of an explainer

A page that reads well and teaches something false is worse than no page. Go back to the sources: neither memory nor the notes used to write the page count as evidence.

## 1. List the claims

Read the whole page, with its headings, tables, drawing labels and scripts. A claim is one statement that can be wrong by itself. List:

- facts, names, dates, definitions, quotations
- numbers, units, formulas and the worked example
- what each script computes, and the sentences it writes in each state
- paths, symbols, line numbers, snippets and the order of the steps
- two parts of the page that contradict each other, or use one word for two things

## 2. Check each one

| Claim about | Evidence |
|---|---|
| Code | The file, opened again: path, symbol, line numbers, every character of the snippet, the condition of each branch |
| A document | The passage itself: its numbers, its conditions, its negations, and what the authors say they did not show |
| A concept | The primary source, not another explanation of it. Where it uses something without defining it, an independent implementation |
| A calculation | Your own, in Python, written without copying the code of the page. For a number that the page derives itself, also what it leaves out |
| A figure | The values that the page shows, against your own calculation: in every state if they are few, otherwise at the start, at both ends of every control and at one point between. For random draws, a larger sample of your own |
| The text beside a figure | Each word names the quantity that the code uses, with the meaning the page gave it before |
| A Visualize scene | Its states against your own sequence, then `python ../mxplain/scripts/check_visualize.py <file.html>` |

To read the values, open the page in a browser that you can drive, or run its functions in Node. Each claim ends as verified, corrected, removed, or not verifiable. An analogy proves nothing: it must be labelled as one and say where it stops being true.

## 3. Correct the page

- Correct what is wrong. Remove what no source supports. Narrow what says more than its source: "always", "never", "ten times faster".
- Something you could not check stays only if the page says so beside it.
- A correction is a new claim: check it too, then read the page once more from the top.
- Fill in the block `data-mxplain="verification"`: the sources opened, the date, and how many claims were verified, corrected, removed and not verifiable. Slips of language do not count. Write the date also in `data-audit`, as `YYYY-MM-DD`.

Then run `python ../mxplain/scripts/build_page.py <file.html>` until it reports no `ERROR`. The path starts at the folder of this skill.

If the user asked only for a report, leave the file as it is and list the corrections.

## 4. Report

- **PASS:** nothing had to be corrected.
- **PASS WITH FIXES:** everything wrong was corrected or removed, and the page was checked again.
- **NEEDS SOURCE:** something the page depends on could not be checked. Say what, and which source would settle it.

Add the four counts and the corrections, the most serious first, at most five unless the user wants them all.
