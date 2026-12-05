<!--
Prose-humanization principles and Italian/cross-language tell checks adapted from
acaprino/text-humanizer (https://github.com/acaprino/text-humanizer, MIT License)
and its upstream blader/humanizer (MIT License). Tailored here for technical
interactive explainers with ADHD-friendly scannability.
-->

# Natural Prose Pass (De-AI Without Losing ADHD Clarity)

Run this pass **after** `mxplain-verify` has locked all facts, numbers, formulas,
and code citations. Its job is to remove robotic "AI explainer" phrasing so the
page reads like a sharp human engineer explaining things directly — while keeping
paragraphs short, scannable, and 100% faithful.

## 1. Non-Negotiable Ground Rules

1. **Never invent.** Add zero facts, examples, numbers, dates, or caveats not
   already verified in Step 4. Fidelity always beats polish.
2. **Keep every commitment intact:**
   - **Entities & numbers:** exact values, units, file paths, line numbers.
   - **Negations & limits:** what is excluded or broken stays excluded or broken.
   - **Modality:** `may` / `può` never becomes `is` / `è`; `must` never softens.
   - **Conditions & order:** keep step order, preconditions (e.g., independence
     assumptions), and scope boundaries untouched.
3. **Never touch protected content:** inline `<code>`, `<pre>`, formulas, SVG
   numeric labels, JS computation code, URLs, verbatim quotes, and `data-*` hooks.
4. **Edit in proportion:** If a paragraph already reads cleanly and naturally,
   leave it alone. Do not add fake casualness, slang, jokes, or forced enthusiasm.

## 2. Balancing Natural Voice with ADHD Readability

- **Keep chunks short (25–55 words per `<p>`), never choppy:** Vary sentence
  length naturally — pair a short anchor sentence with a fuller explanatory one.
  Never turn prose into advertising staccato (*"Fast. Clean. Simple."*).
- **Register:** Default to `docs` register — direct, concrete, present tense,
  impersonal or plain *"you"* / *"tu"*. No first-person lecturing, no rhetorical
  fluff, no throat-clearing intros.
- **Concrete before abstract:** Keep the lead sentence anchored on what actually
  happens in the real system before naming abstractions.

## 3. High-Signal AI Tells to Remove (All Languages)

1. **Inflated significance / puffery:** Cut *"pivotal"*, *"crucial role"*,
   *"game-changer"*, *"evolving landscape"*, *"stands as a testament"*,
   *"riveste un ruolo fondamentale"*, *"punto di svolta"*. State the plain fact.
2. **Trailing participial / gerund riders:** Cut tacked-on *"...ensuring..."*,
   *"...highlighting..."*, *"...garantendo..."*, *"...sottolineando..."*,
   *"...costruendo..."*. Either drop the filler rider or give a real consequence
   its own short sentence.
3. **Copula avoidance:** Replace *"serves as"*, *"functions as"*, *"funge da"*,
   *"si configura come"* with plain *"is"* / *"è"* / *"has"* / *"ha"* (or an
   exact action verb).
4. **Formulaic negative parallelisms:** Cut repeated *"Not only X, but also Y"* /
   *"Non solo X, ma anche Y"* when used as filler. Keep real technical contrasts
   (*"Non è un errore di token: la sessione è scaduta"*).
5. **Em-dash and spaced-hyphen asides in prose:** Replace `—`, `–`, `--`, and
   ` - ` used as parenthetical connectors in running prose with commas, a period
   + new sentence, a colon, or parentheses. *(Exempt: numeric ranges like `2–512`,
   math minus signs `−`, hyphenated compounds like `self-attention`, and code.)*
6. **Mechanical boldface spam:** Bold only defined terms, UI control names, or
   one key anchor per block — never bold whole paragraphs or decorative phrases.
7. **Meta-commentary & redundant closers:** Cut *"In this section we will
   explore..."*, *"It is worth noting that..."*, *"Let's dive in"*, *"In
   conclusione..."*, *"Questa distinzione è fondamentale"*. Start with the
   substance and stop when the point is clear.
8. **Title Case in headings:** Always use sentence case (preserve proper nouns
   and acronyms).

## 4. Italian-Specific Checks (Mandatory When Output Is Italian)

When generating an Italian HTML explainer:
- **Cut burocratese & empty-verb nominalizations:** *effettuare una verifica* ->
  *verificare*; *procedere alla cancellazione* -> *cancellare*; *al fine di* ->
  *per*; *risulta essere* -> *è*; *vi sono* -> *ci sono*; *in merito a* -> *su*.
- **Watch overused AI Italian verbs/nouns in clusters:** *sottolineare*,
  *evidenziare*, *importanza*, *mirato*, *innovativo*, *impattare* (prefer
  *riguardare*, *incidere su*, *toccare* when more precise).
- **Avoid English calques:** no serial comma before *e* (*A, B e C*); prefer
  *avere senso* over *fare senso*, *rendersi conto* over *realizzare* ("realize").
- **Keep natural Italian syntax:** Do not force an explicit subject into every
  sentence, do not ban natural synonyms when the referent stays clear, and keep
  standard technical terms (*token*, *deploy*, *API*, *cache*) instead of stiff
  translations.
- **Keep native accents exact:** `È` (never `E'`), `perché`/`poiché`/`né`
  (acute), `è`/`cioè` (grave), no space before `: ; ! ?`.

## 5. Execution & 5-Point Fidelity Gate

1. Scan all visible HTML prose (`<p>`, `<li>`, `<summary>`, `<h3>`, `.live-note`)
   and mark AI tells. (If the host has an external `text-humanizer` agent
   available, you may delegate prose-only text in `docs` register at `light`
   level and merge back into the HTML without altering markup.)
2. Rewrite flagged passages around their concrete point, then read aloud mentally
   for natural rhythm and ADHD scannability.
3. Run the **5-point fidelity check** against the Step 4 verified HTML:
   - Entities & numbers identical?
   - Negations intact?
   - Modality unchanged?
   - Conditions, caveats, and step order preserved?
   - Code, formulas, and quotes verbatim?
4. Proceed to `validate_explainer.py`.
