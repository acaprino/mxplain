# Source-Mode Intake Playbooks

Adapt your intake, grounding, and diagram choices to what the user gives you.
All four modes output the same fixed technical-minimalist HTML structure.

## Mode 1: Abstract Concept
*Examples: Transformer attention, HTTPS/TLS 1.3, CAP theorem, Fourier transform,
options pricing, CRISPR, Bayesian inference.*

1. **Ground first:** Identify the canonical primary definition, original paper or
   RFC/spec, and exact equations or invariants. Verify edge cases before drafting.
2. **Toy data rule:** Build Layer 2 around a concrete tiny dataset (e.g., 3–4
   words with 2D or 4D vectors, a 4-node graph, a 3-step handshake) whose exact
   arithmetic can be checked by hand and recomputed live in JS.
3. **Analogy limit:** State explicitly where the real-world metaphor diverges
   from the true mechanism.
4. **Comparison table:** Contrast the concept against its historical predecessor
   or its closest confused cousin.

## Mode 2: Paper / Article / PDF / Transcript
*Examples: arXiv paper, engineering blog post, RFC, technical whitepaper, lecture
transcript.*

1. **Read the full primary source first:** Do not summarize from an abstract
   alone. Extract:
   - The core problem & why prior work fell short
   - The actual method / algorithm / key argument
   - Key empirical results with exact numbers, baselines, and datasets
   - Limitations, assumptions, and failure modes stated by the authors
2. **Re-order for comprehension:** Never mirror the paper's section numbers if a
   different order teaches faster. Put the concrete toy walkthrough *before*
   formal notation; move ablations and proofs into collapsible `<details>`.
3. **Citation grounding:** Cite specific section numbers, tables, or equations
   from the source in the Verification Ledger. Never extrapolate results beyond
   what the authors actually measured.

## Mode 3: Process / Architecture / Decision
*Examples: CI/CD pipeline, incident postmortem, OAuth2 PKCE flow, hiring/triage
workflow, database migration strategy, "Redis vs Postgres queues".*

1. **Map actors, state, and failure modes:** List every participant, every state
   transition, and what happens when a step times out, rejects, or retries.
2. **Interactive visual:** Prefer a **Step-Through Flow Diagram** where the
   reader can toggle **Happy Path vs. Failure Path** (e.g., expired token,
   network retry, race condition) and watch how state reacts.
3. **Comparison table:** Compare concrete decision options across real criteria
   (latency, consistency, operational complexity, failure recovery, when to choose).
4. **Failure & edge-case disclosures (`<details>`):** Document concrete failure
   modes, rollback triggers, and operational limits without bloating the main spine.

## Mode 4: Bug Fix / Feature / Page / Library (Vibecoding)
*Examples: "Explain this bug fix", "How does this page/screen work?", "What does
this library do in our stack?", "Walk me through this feature or PR."*

Delegate repository or diff intake to
[mxplain-codebase](../../mxplain-codebase/SKILL.md) (or keep here when
explaining an external library/API):
1. **Orient first (`data-mxplain="context"`):**
   - *Bug fix:* impacted user feature -> observable symptom & root cause -> blast radius (what changed vs. untouched).
   - *Page / Feature:* what the user sees/does -> which APIs/state/files power it -> boundaries & side effects.
   - *Library / Tool:* exact problem it solves in the project -> where it sits in the stack -> what it replaces or leaves to your own code.
2. **Layer 2 (`analogy`):** Walk through **one concrete real scenario** (failing
   input *Before* -> fixed *After*; one click on the page; one real library call)
   before showing abstractions.
3. **Layer 3 (`mechanism`):** Build an interactive **Execution / Before-After
   Stepper** grounded in verified `file:line` references (or real API lifecycle)
   + crisp *Before vs. After* / *Option X vs. Y* table + `<details>` for edge
   cases, gotchas, and regression checks.

## Mode 5: Codebase Architecture / Source-Code Mechanism
*Examples: "Explain this repo", "How does auth middleware work in `src/`?",
"Trace how a query executes in this engine."*

- Delegate intake and code tracing to
  [mxplain-codebase](../../mxplain-codebase/SKILL.md) and its
  [code-tracing.md](../../mxplain-codebase/references/code-tracing.md).
- Every claim, diagram box, and snippet must trace to verified `file:line`
  locations in the actual repository.
