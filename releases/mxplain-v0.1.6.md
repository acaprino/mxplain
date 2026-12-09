# MXplain 0.1.6

MXplain's audit now starts when you only say that an existing explainer looks wrong: numbers that do not add up, a simulation showing NaN or impossible values, a statement its source never made, code citations that do not match the code. The two entries that write a new explainer are unchanged. Built with MXplain's own builder on the current Muro, which keeps its audit and player tools in every adapter.

What a source prescribes is unchanged: no rule, number, condition or pinned commit moved. The words that select a capability changed, in the package description, the entries and the intents, and the trigger and routing cases gained first-person complaints and near misses. Built with Muro 0.0.5 at commit 93749f0 from the inputs this file already carried.

Verified: the package validates and builds, and the file passes `muro project verify`. A fresh model session that saw only the skill descriptions answered the whole trigger suite: 23 of 24 cases as expected (16 to invoke, 8 to leave alone). Another answered the 2 new routing cases from the catalog: 2 of 2 as expected. One run per case; the routing cases from earlier versions were checked for validity, not answered again. One trigger case that was already in the suite (`visualize-required-unavailable`, expected to abstain) was answered with the explain entry; that entry and that case are unchanged in this version.

Not executed: no session on a real host (Claude Code, Codex and the others), and no capability was run.

- The catalog is 3 capabilities from 1 input.

Released from `mxplain.mp` (SHA-256 `4273cd08b63e37154cc72da4cc884e428535f46f3394f6e4ac07db61134d2af6`) as pushed to acaprino/mxplain at commit `aa5f4c323a4a8b5af963d700bd79faa02e5f4837`; the store was written by Muro at commit `93749f03924b33f0bbd8bbeafdc24909cbae4066`.
