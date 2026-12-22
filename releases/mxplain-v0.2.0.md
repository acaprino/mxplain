# MXplain 0.2.0

MXplain is written from scratch and depends on no outside project. The agent now writes only the content of a page, and the check opens the page in a real browser.

- `build_page.py` puts the content in a finished offline page: colours for light and dark, type, headings, keyboard focus, print and the full-screen view. In trials with the same model, two runs for each version and subject, a page about a concept cost 0.39 $ instead of 0.89 $ and a page about a bug fix 0.41 $ instead of 0.54 $.
- The check opens the page in an installed Chrome, Edge or Chromium at two widths and works every control. It reports script errors, requests to the network, sideways scrolling, labels too small to read, labels cut by the edge of their drawing, and controls that change nothing. Without a browser it says so and checks the source alone.
- The guidance on writing, on figures and on the page fits on three short sheets. The separate prose skill is gone: a pass after the check of the facts could change them again.
- Every claim is checked against its source with a defined list: numbers, quotes, code, computed values and the states of each figure. A correction is checked again.
- Visualize stays an optional external player. No text or licence of another project is carried.

- Moves mxplain-skills from commit d0055c7 to commit 879a959.
- The catalog is 3 capabilities from 1 input.

Released from `mxplain.mp` (SHA-256 `be4438e7e9e9217125e13f7af3434cc3929c0747ab9f63831b9dde9acd0fc0a6`) as pushed to acaprino/mxplain at commit `ae8a9de04520f3471878df7289d261ce611adeba`; the store was written by Mukade at commit `da9a3364ee2f5169f04e7e2c20011b1fa0adb786`.
