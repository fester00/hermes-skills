# One self-contained HTML

Use when the deliverable is a single file: double-click, no server, no network.

## Why inlining works

An **inline** `<script type="module">` has no imports to fetch, so it runs from
`file://`. External `src=` scripts and module specifiers do not: the browser blocks
them as cross-origin. That is the whole difference — no bundler or server required.

## Build order

Concatenate into one `<script type="module">`:

1. **three.module.js** — the file ends with a single `export { A, B, … };`. Replace that
   keyword with `return {` and wrap the body: `const THREE = (function(){ 'use strict'; … })();`.
   The export list is plain shorthand, so `return { Scene, Mesh, … }` is a valid namespace.
2. **OrbitControls.js** — delete the leading `import { … } from 'three';` block, destructure
   those names from `THREE` at the top of its own wrapper, delete `export { OrbitControls };`,
   and `return OrbitControls;`.
3. **Painter modules** (skins, plates, anything canvas-only) — `export function` → `function`,
   return `{ …names… }` from the wrapper.
4. **App** — strip its leading imports, destructure the painter functions from those
   namespaces, wrap in an IIFE.
5. **Head/CSS/HUD** — reuse everything from `index.html` up to `<script type="importmap">`
   (or `</body>` if there is no importmap), then append the bundle.

`scripts/bundle_single_file.py` does exactly this; run it and then verify in a browser.

## Pitfalls

- **Top-level `const` collides across modules.** three.js and OrbitControls both declare
  `const _ray`; flat concatenation dies with `Identifier '_ray' has already been declared`.
  Wrap each module in its own IIFE — renaming symbols breaks internal references.
- **`export` left in place breaks the wrapper.** Inside a module it is legal and silently
  exports instead of returning; strip it, do not leave it "harmless".
- **Find the export block with `rindex('export {')`.** Earlier occurrences of the words
  exist in three's source; splitting on the first one truncates the library.
- **Hardcode the data.** A single file cannot `fetch('../profiles.json')`. Inline the same
  array shape and keep the `.map(decorate)` step, so palettes and roles still work.
- **Check syntax before opening the page**: extract the bundle and `node --check file.mjs`.
  It catches collisions and stray imports in seconds, where the browser shows only a blank
  loader.

## Verify

Open `file:///abs/path/page.html`:

```python
js("JSON.stringify(window.__errors||[])")                 # []
js("document.querySelector('canvas').width")              # matches viewport
js("JSON.stringify(performance.getEntriesByType('resource').map(r => r.name))")  # [] — nothing fetched
```

Then click a HUD button and read the camera back: the fly-to must move it. A page that
renders but does not react is usually an exception thrown after the first frame.

Expect ~1.4 MB for three r160 plus a furnished scene; that is the price of no server and
no build step. Do not hand-minify.
