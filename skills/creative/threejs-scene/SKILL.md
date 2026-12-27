---
name: threejs-scene
description: Use when building or verifying a Three.js 3D page.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [threejs, webgl, 3d, canvas-textures, orbit-controls, single-page, browser-verification]
    related_skills: [p5js, cc-artifact-design]
---

# Three.js scene in one page

## When to Use

Any request for an interactive 3D web page: office / room / house walkthroughs, blocky or low-poly characters, procedural canvas textures applied to 3D geometry, product or data spaces, or "make it a one-page 3D site" with an orbit camera. Also load it when an existing Three.js page needs a camera, lighting, framing or texture bug fixed.

Build a self-contained 3D page (rooms, characters, HUD, orbit camera) and prove it renders before reporting it done.

## Procedure

1. **Vendor the runtime.** Download `build/three.module.js` and `examples/jsm/controls/OrbitControls.js` into `js/vendor/`. `index.html` needs an importmap `{"three": "./js/vendor/three.module.js"}` — OrbitControls imports the bare specifier `three`. Local files keep the page working without network.
2. **Serve over HTTP.** `python3 -m http.server 8765` started with `terminal(background=true)`; the foreground form is refused as a long-lived process. `file://` blocks ES modules — say so in the README instead of debugging a blank page.
3. **Inject an error collector before the module**: `window.__errors=[]` plus `error` / `unhandledrejection` listeners. An empty array after reload is the cheapest proof the scene booted.
4. **Data first, geometry second.** Keep entities in one array (id, role, palette, prop kind) and derive the layout from its length. A hardcoded room count silently drifts from the data.
5. **Rooms as groups in local space.** Model each room with local `+z` facing the access side, then rotate the group `0` or `π`. All furniture coordinates are then written once and reused on both sides.
6. **Camera.** OrbitControls with `enableDamping`, `minDistance` 2–3, `maxDistance` ~3× the scene span, polar clamp 0.1–1.45. Fly-to = store a `{pos, target}` goal and lerp each frame by `1 - exp(-dt*5)`; assigning `camera.position` on click fights the damping and jumps. Framing is arithmetic, not taste: a subject of height H needs `(H/2)/tan(fov/2)` metres (38° fov → ≈1.45×H), so a 5.6 m deep room wants ~8 m and crops its back wall at 6. A two-row office around a corridor only reads in one shot from ~55–65° elevation. Expose `focusRoom(i)` and `resetView()` on the debug handle so captures and tests drive the camera instead of clicking buttons.
7. **Light.** ACES tone mapping, exposure ~1.15, hemisphere ~1.2, one shadow-casting directional. PointLights are candela with decay 2 (r160 default): **intensity 3–6** for room scale, not 20–30.
8. **Verify with screenshots at 1600×900**, fix until it reads, then assert orbit and zoom actually move the camera — recipe in `references/browser-verification.md`. That file carries two capture paths: the attached browser for interaction assertions, and a session-free headless CLI that applies camera presets from the query string when you need many angles fast.

## Ship one file

When the deliverable is a single page the user opens by double-click, inline everything —
three.js, OrbitControls, painters, app — into one `<script type="module">`. An inline module
has no imports to fetch, so it runs from `file://`; external module scripts do not.

- **Wrap every module in its own IIFE.** three.js and OrbitControls both declare top-level
  `const _ray`, so a flat concatenation dies with "Identifier '_ray' has already been declared".
- **Namespace names become top-level identifiers in the bundle.** A namespace called `PROPS`
  collides with an app-level `let PROPS = null` and the page dies with `ReferenceError: Cannot
  access 'PROPS' before initialization`. Prefix the namespaces (`PROPS_KIT`, `PAINTERS`) or have
  the bundler reject a namespace name that the app also declares.
- three.js ends in one `export { … }` — turn it into `return { … }` to obtain the `THREE`
  namespace; strip `import`/`export` elsewhere and destructure what each wrapper uses.
- A single file cannot fetch data: inline the entity array and keep the same decoration step,
  so palettes and labels still come from one place.
- `node --check` the extracted bundle before opening the page — it catches collisions in
  seconds where the browser only shows a blank loader.

Recipe: `references/single-file-bundling.md`. Runner: `scripts/bundle_single_file.py`.

## Pitfalls

- **OrbitControls silently clamps the camera** to `minDistance`/`maxDistance`. A scripted close-up ends up metres away and every later screenshot lies about framing: lower `minDistance` first, then read `camera.position` back after `controls.update()`.
- **Walls hide interiors from every non-frontal angle.** Register each wall with its inward normal and fade (`opacity` 0.12–0.15, `depthWrite=false`) those where `dot(camera - roomCenter, normal) < 0`. Props mounted on a wall must carry that wall's **outward** normal, or a name plate fades exactly when it should be readable.
- **Physical point lights blow out nearby geometry.** Dark hair rendering light grey, or a white blob where a dark object should be, means the lamp sits ~0.7 m away at intensity ~9 — drop intensity or raise the fixture. Never fix it with albedo.
- **Emissive maps wash boards out.** `emissiveIntensity` 0.1–0.15 with the same canvas as `emissiveMap`; higher turns a diagram into a white rectangle under room light.
- **Pixel art needs `NearestFilter` + `colorSpace = SRGBColorSpace`** on the `CanvasTexture`, otherwise glyphs and edges smear.
- **Text on a 64×96 jersey texture**: 5×7 glyphs at scale 2 fit only 4 characters across; long names need a balanced two-line split, never a smaller font (see `references/minecraft-characters.md`).
- **A stylesheet that never applied looks exactly like low contrast.** Composing `index.html`
  from a fragment via `html.index('<style>')` lands on the literal `<style>` inside a leading HTML
  comment, so the whole block ships commented out: `:root` custom properties read empty and
  translucent panels render washed out over a bright scene. Strip comments before searching (or
  anchor on `\n<style>\n`), then prove it with `getComputedStyle(el).getPropertyValue('--panel')`
  and `.backgroundColor` — a screenshot cannot tell "low opacity by design" from "CSS absent".
- **Judge walls and framing from the default camera, not from a close-up.** A room you framed for
  one profile can look perfect while the overview hides three others behind their own walls;
  capture the reset view first, then the close-ups, and only then tune individual rooms.

## Delegating the leaf modules

Pixel textures, plates and other self-contained painters delegate well: give the child an exact contract (absolute path, export signatures with defaults, "no imports", canvas-only), demand a self-check in headless Chrome, then integrate and screenshot it yourself. A child's "verified" is a hint, not proof — the integration render is the proof. Expect useful edge cases back (transparent canvas corners, minimum font size) and apply them to the material/params rather than dismissing them.

Two things the child will not police for you: **the polycount** (put a triangle budget in the contract and ask for the measured number back — five props totalling under 4000 tris is achievable and keeps the scene light) and **path drift in its own test stand** (a stand one directory deeper turns your `../js/vendor/` importmap into `../../js/vendor/`, so its screenshots prove the module, not your wiring). Neither is a defect — just never skip your own render of the assembled artifact.

## Output conventions (this user)

UI copy, README and the report are Russian; code identifiers stay English. The report is short: what was built, the path, how to open it, and what was actually verified — not a replay of iterations.

## Support files

- `references/browser-verification.md` — CDP recipe: 1600×900 viewport, error/loader checks, camera hook, session-free CLI capture with query-string presets, computed-style probe, mouse-drag and wheel assertions, screenshot handling.
- `references/minecraft-characters.md` — blocky character proportions, per-face materials, canvas skins, jersey-name fitting, desk pose.
- `templates/scene-starter.html` — copy-and-extend page: importmap, error collector, renderer, orbit camera, lights, animation loop.
- `references/single-file-bundling.md` — collapse the modular project into one HTML: module wrappers, `file://` verification, why ~1.4 MB is expected.
- `scripts/bundle_single_file.py` — does that bundling: `--html --three --orbit --module NAME=path --app --out`, with a `node --check` gate.
