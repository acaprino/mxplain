# Writing the page

Write from your list of checked facts, as someone who knows the subject well and is telling it to a colleague at the next desk.

The reader is technical and wants the point in half a minute, then a real understanding in ten. Many have ADHD, or are tired and interrupted: long blocks lose them, they forget what has scrolled away, and they need to see where they are.

Write final prose the first time. A later polishing pass can alter facts that were already checked.

## Order

Use these three layers in this order, even when the source is arranged differently. A validator looks for the attributes, so copy them exactly.

**`data-layer="tldr"`** must be useful to someone who reads nothing else.

1. Two plain sentences: what it is or what changed, then why it exists.
2. The main figure.
3. A block `data-mxplain="context"` with three short answers: which feature, user flow or field it touches; what fails or is missing without it; what is in scope and what is not.
4. Prerequisites for beginners, in a closed `<details>`.

**`data-layer="analogy"`** starts with a worked example: small real numbers or strings, followed through to the result. General notation comes after it, because the reader can then match each symbol to a value already seen. Add one analogy only if it explains something the example does not. Label it as an analogy and say where it stops being true.

**`data-layer="mechanism"`** explains how it really works.

1. Three to six steps. Each says what comes in, what happens to it and what comes out. When one step feeds the next, call the thing passed on by the same name in both.
2. A table comparing it with the nearest alternative or, for a change, with the state before.
3. Proofs, edge cases and pitfalls, in closed `<details>`.

Close the page with a block `data-mxplain="verification"` listing the sources and the outcome of the fact check.

Label a card when the reader could mistake what kind of statement it holds:

- Verified: checked against a source.
- Analogy: a comparison, true only up to a point.
- Computed live: calculated by the page itself.
- Limit: where the claim or the method stops holding.

## Portions

- Give each paragraph one idea, in about 25 to 55 words; do not pad a shorter one that is complete. The validator warns above 75 and refuses above 110. When a paragraph runs over, look for the second idea and split there.
- Show at most five cards, steps, rows or bullets in a group. If there are more, show those needed to follow the main line and move the others, without dropping any, to a `<details>` whose summary names what is inside. Six mechanism steps stay visible as two groups of three, each with its heading, because a hidden step breaks the chain.
- Put one action in each step, so that a reader who was interrupted can find the place again.
- When a symbol or term returns far from its definition, recall it there in two or three words ("`k`, the retry count") instead of sending the reader back up.
- Make each heading state what its section says, in sentence case: "The cache is cleared too late", rather than "Cache behaviour". The headings alone should give the outline of the explanation.

## What to say

- Say what happens in the running system, then give its abstract name.
- For a fault, tell what was observed, what caused it and what fixes it, in a neutral tone.
- Carry over the certainty of the source. "May" stays "may", a negation stays, and a measurement keeps its conditions: "40 ms on a cold cache", not "40 ms".
- Begin each section with its content and end it at the last fact. Leave out previews, recaps, remarks on importance, closing morals and invitations to read on. Add a quiz only if the user asked for one.

## How to word it

- Use the language of the user's request for everything visible, including labels, buttons, captions and table headings. Attribute values and code stay as they are. Keep a technical term in the form the field uses, even when that is English.
- Join clauses with a word, comma, colon or full stop. The validator warns about dashes used as connectors; numeric ranges, minus signs, compound words and code are exempt.
- Use bold for a term where you define it and for the name of a control. Elsewhere it hides those two.

## Example

Before:

> Connection pooling is a powerful technique that plays a key role in performance — let's see why. PostgreSQL forks a server process for every connection, which can add milliseconds to a request. By reusing connections, a pool elegantly avoids this cost.

After:

> When a client connects, PostgreSQL forks a server process for it, and this can add milliseconds to a request. A **connection pool** avoids that cost by reusing connections.

The facts and the "can" are unchanged. The event now comes before its name, and the sentence that only announced the subject is gone.

## Last reading

Read the page once from top to bottom as its reader. Remove every sentence that tells nothing from the list of facts, and compare every number, condition and negation with the list.

The worked example and the labelled analogy illustrate those facts, so keep them, but recompute the example's own numbers. Correct only what fails these checks.
