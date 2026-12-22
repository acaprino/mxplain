# Figures

A validator opens the page at 390 and 1280 pixels and operates every control. Errors: script errors, sideways page scroll at 390. Warnings: an SVG label under 11 pixels at 390, a label cut at the edge of its drawing, the first control below the first desktop screen, a control that changes nothing, `NaN`, `undefined` or `Infinity` after use.

## Choose the figure

Build the figure in which the reader changes one thing and sees the consequence the page is about. Add a second only if it answers a different question. If a sentence or small table does it better, use that.

| The reader asks | Build |
|---|---|
| How does the result depend on this quantity? | Sliders with a live reading or plot |
| What happens, in what order, and where does it fail? | A stepper with the current state, its `file:line` or message, and the failing path |
| What does this operation do to the structure? | A small structure whose operations mark what they visited |
| What changed between the versions? | Two states of one drawing |
| Which option wins, and when? | A scenario switch that recomputes the comparison |

## Place it and start it

- Put the figure right after the two opening sentences, controls above the drawing, so the first control is on screen at 1280 × 900.
- Use a small real case, checkable by hand, that is also the page's concrete example.
- Make the initial state show something true and interesting. Say in one line what to try.
- Move things only when the reader acts. With reduced motion, show the same without movement.

## Keep it legible on a phone

At 390 pixels the figure gets about 324. There a 900-unit canvas shrinks 14-unit labels to 5 pixels.

- Draw on a canvas up to 340 units wide, with labels of 12 units or more. The page never shows it smaller than its canvas.
- Stack vertically what would sit in a row.
- Build boxes and text in HTML, where text wraps. Keep SVG for what must be drawn.
- Let what is wide by nature, like a timeline, keep its size and scroll in `.svg-wrap`, the part that matters visible first.
- Size boxes for their longest label in a wider font than yours. Route connectors around text, with arrowheads where direction matters. Keep gaps equal and drop shapes that say nothing.
- Take every colour from the page variables, for both themes. Give `--accent` to what the reader changes and what responds; add a word, outline or dash wherever colour carries meaning.

## Show two states of one thing

Keep unchanged parts at the same coordinates, so the eye finds the difference. Label each change in words (added, removed, moved, modified, connected elsewhere) and by shape or line style. List the changes beside the drawing in the order they are met. Offer a switch, or show both, stacked on a phone.

## Compute, then describe

- Put the real rule in one pure function. Take every number and shape from it, and check your prose against it.
- Clamp values so no impossible state appears, such as a sum over 100%. Give randomness a fixed seed.
- Use native controls with a visible label and current value, at least 44 pixels high, and `aria-pressed` on choice buttons. With several controls, add a reset.
- Give each informative SVG `role="img"`, a short name and a description rewritten with each state. Put `aria-hidden="true"` on decorative ones.
- Write the result as one plain sentence in an `aria-live="polite"` element.
- Wrap each script in its own function, with no library, network, global or inline `on…` attribute. Prefix ids per figure to keep them unique.

## Example

```html
<figure class="figure-panel" id="retry">
  <figcaption class="figure-header"><h3 class="figure-title">What a cap does to retry waits</h3>
    <span class="badge badge-computed">Computed</span></figcaption>
  <div class="figure-body">
    <p>Each wait doubles, starting at 1 s. Lower the cap and watch the last retries.</p>
    <div class="controls-row">
      <label>Retries: <span class="tabular" id="retry-nv"></span>
        <input id="retry-n" type="range" min="1" max="6" value="6"></label>
      <label>Longest wait allowed: <span class="tabular" id="retry-cv"></span>
        <input id="retry-c" type="range" min="1" max="32" value="8"></label>
      <button class="btn" id="retry-r">Reset</button>
    </div>
    <div class="svg-wrap" role="region" aria-label="Retry waits">
      <svg viewBox="0 0 320 168" role="img" aria-labelledby="retry-t" aria-describedby="retry-d">
        <title id="retry-t">Wait before each retry</title><desc id="retry-d"></desc>
        <g id="retry-g" font-size="12" style="fill:var(--ink)"></g>
      </svg>
    </div>
    <p>Dashed outline: wait without the cap.</p>
    <p class="tabular" id="retry-s" aria-live="polite"></p>
  </div>
</figure>
<script>
(function () {
  const $ = k => document.getElementById('retry-' + k), n = $('n'), c = $('c');
  const sum = a => a.reduce((x, y) => x + y, 0);
  function waits(count, cap) {
    const free = Array.from({ length: count }, (_, i) => 2 ** i);
    return { free, real: free.map(w => Math.min(w, cap)) };
  }
  function draw() {
    const { free, real } = waits(+n.value, +c.value), a = sum(real), b = sum(free);
    $('nv').textContent = n.value; $('cv').textContent = c.value + ' s';
    $('g').innerHTML = real.map((w, i) => `<g transform="translate(0 ${i * 28})"><text y="18">Retry ${i + 1}</text>
      <rect x="54" y="4" width="${free[i] * 5}" height="20" style="fill:none;stroke:var(--border-strong);stroke-dasharray:3 3"/>
      <rect x="54" y="4" width="${w * 5}" height="20" style="fill:var(--accent)"/>
      <text x="222" y="18">${w} s${w < free[i] ? `, was ${free[i]} s` : ''}</text></g>`).join('');
    $('d').textContent = `Waits: ${real.join(', ')} s. Without the cap: ${free.join(', ')} s.`;
    $('s').textContent = `Total wait: ${a} s` + (a < b ? `, instead of ${b} s without the cap.` : '. The cap shortens nothing here.');
  }
  [n, c].forEach(el => el.addEventListener('input', draw));
  $('r').addEventListener('click', () => { n.value = 6; c.value = 8; draw(); });
  draw();
})();
</script>
```

## Comparison tables

Include at least one per page: the two things readers confuse most, or before and after. One deciding criterion per row, a few words per cell. Give every `<th>` a `scope`, right-align numbers with `class="num"` and wrap the table in `.table-wrap`.
