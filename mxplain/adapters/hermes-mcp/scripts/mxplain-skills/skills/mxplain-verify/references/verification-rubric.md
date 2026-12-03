# Fact-Checking & Anti-Hallucination Rubric

This rubric governs `mxplain-verify`. Every checkable claim in an explainer must
pass through these checks before delivery.

## 1. Epistemic Classification

Every substantive statement belongs in exactly one category:

| Category | Meaning | Required Presentation |
| :--- | :--- | :--- |
| `Verified` | Directly supported by a primary source, real code, or exact computation | Plain authoritative statement; source cited in Verification Ledger |
| `Computed` | Live value calculated by JS from verified equations/rules | Must pass JS-vs-formula parity check |
| `Analogy` | Pedagogical metaphor or simplified mental model | Must carry an explicit `Analogy` badge AND a "Where this analogy breaks" limit |
| `Unverifiable` | Source unavailable offline or claim cannot be checked right now | Never present as fact; either cut it or explicitly flag it to the user |

## 2. Severity Tiers for Findings

### Critical (Blocks Delivery — Must Fix or Cut)
- **Fabricated or wrong numbers:** Wrong constants, benchmark scores, dates,
  parameter counts, or toy arithmetic that doesn't add up.
- **Broken formula or JS simulation mismatch:** Prose gives equation `A` while
  the interactive JS computes equation `B` (or uses hardcoded fake curves).
- **Misread code / phantom symbol:** Cited file path, function name, line range,
  or control-flow branch does not exist in the repository.
- **Inverted caveat:** Summarizing a paper or spec while dropping the condition
  under which the result holds (e.g., claiming O(1) worst-case when it is amortized).

### Moderate (Fix Before Delivery)
- **Unlabeled analogy:** A metaphor stated as literal truth without an `Analogy`
  tag or breakdown limit.
- **Overstated generality:** Words like *"always"*, *"never"*, *"10x faster"*
  without scope or source.
- **Stale line ranges:** Code behavior is right, but line numbers drifted by a
  few lines from the actual file.

### Minor (Improve When Practical)
- Ambiguous variable names between prose and diagram labels.
- Missing units on chart axes or table headers.

## 3. Mathematical & Interactive Widget Parity Protocol

Whenever an explainer contains worked numbers or interactive `<script>` math:
1. Extract the exact formula and input values from the HTML/JS.
2. Run a short Python check (or exact arithmetic verification) on at least 2
   concrete input states (including an edge/extreme slider setting).
3. Confirm that:
   - Displayed intermediate values match the final output (e.g., attention weights
     sum to `1.00`, dot products match elementwise sum of products).
   - Edge slider positions do not produce `NaN`, `Infinity`, division by zero, or
     clipped SVG coordinates.

## 4. Verdict Criteria

- **`PASS`**: Zero Critical or Moderate issues; zero `Unverifiable` claims left
  masquerading as verified facts.
- **`PASS WITH FIXES`**: One or more Critical/Moderate issues were found during
  audit and repaired directly in the HTML file; re-validation passed.
- **`NEEDS SOURCE`**: Essential claims could not be verified because primary
  sources were unavailable; report the exact unverified items to the user.
