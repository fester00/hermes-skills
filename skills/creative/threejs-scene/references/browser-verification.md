# Verifying a WebGL page in a real browser

Two capture paths. Use the attached browser for interaction assertions (orbit, zoom, clicks);
use the session-free CLI when you need many camera angles fast and no interaction.

## Path A — attached browser (`browser_exec`)

Use `new_tab` / `goto_url` / `wait_for_load` / `js` / `cdp` / `capture_screenshot`.

### Viewport

```python
cdp('Emulation.setDeviceMetricsOverride', width=1600, height=900, deviceScaleFactor=1, mobile=False)
```

Re-apply after every navigation or new tab — the override is per target and resets, and a 780×380 pane hides half the scene.

### Boot check

1. `goto_url(url)` → `wait_for_load()` → `time.sleep(2–3)` for first frames and canvas textures.
2. `js("JSON.stringify(window.__errors||[])")` → must be `[]`.
3. `js("!!document.getElementById('loader')")` → `false` once a frame rendered.
4. `js("(() => { const c=document.querySelector('canvas'); return c ? c.width+'x'+c.height : 'none'; })()")`.

### Camera hook for close-ups

Export `window.__office = { THREE, scene, camera, controls, renderer, focusRoom, resetView }` at
the end of the module — the app's own fly-to and reset are then drivable by name, which beats
re-deriving `{pos, target}` per capture:

```python
js("window.__office.focusRoom(2)")      # let the app frame its own room
js("window.__office.resetView()")
js("(() => { const o = window.__office; o.camera.position.set(x, y, z); o.controls.target.set(tx, ty, tz); o.controls.update(); })()")
```

Read `o.camera.position` back: OrbitControls clamps to `minDistance`/`maxDistance`, so a requested close-up can be pushed metres away — check the number instead of trusting the screenshot.

### Proving orbit + zoom

```python
before = js("window.__office.camera.position.toArray().join(',')")
cdp('Input.dispatchMouseEvent', type='mousePressed', x=760, y=430, button='left', clickCount=1)
for x in range(760, 640, -20):
    cdp('Input.dispatchMouseEvent', type='mouseMoved', x=x, y=430, button='left')
    time.sleep(0.05)
cdp('Input.dispatchMouseEvent', type='mouseReleased', x=640, y=430, button='left', clickCount=1)
cdp('Input.dispatchMouseEvent', type='mouseWheel', x=700, y=430, deltaX=0, deltaY=-320)
```

Camera position must change. Unchanged means the controls never attached (wrong element, or `OrbitControls` imported from a second three copy).

### Screenshots

`capture_screenshot()` prints a path, and every call overwrites the **same** file — `shutil.copy` it out before the next capture. In a multi-capture call only the final image reaches vision, so take one screenshot per call when each frame matters.

### Perf sanity

```python
js("(() => { const i = window.__office.renderer.info; return JSON.stringify({calls:i.render.calls, tris:i.render.triangles, tex:i.memory.textures}); })()")
```

A few hundred draw calls is normal for furnished rooms; thousands means merge static geometry or instance repeats.

## Path B — session-free CLI captures with presets

No attached browser needed, so this survives a lost CDP session and works in CI. Copy the page,
inject one classic script that waits for the debug handle and applies a camera preset from the
query string, then let `--screenshot` take the frame:

```bash
inject='<script>(function(){var p=new URLSearchParams(location.search);var pre=p.get("preset"),n=0;
var t=setInterval(function(){if(!window.__office){if(++n>500)clearInterval(t);return;}clearInterval(t);
var o=window.__office;if(pre&&pre.indexOf("focus:")===0){o.focusRoom(Number(pre.split(":")[1]));}
else if(pre==="reset"){o.resetView();}document.title="ready";},20);})();</script>'
/usr/bin/google-chrome --headless=new --disable-gpu --enable-unsafe-swiftshader --hide-scrollbars \
  --window-size=1600,900 --virtual-time-budget=9000 --force-device-scale-factor=1 \
  --screenshot=/tmp/r1.png "file:///tmp/page.html?preset=focus:1"
```

- Inject as the last element before `</body>`; a classic script can poll for a module's export, so
  the preset applies after the module has booted.
- `--virtual-time-budget` must exceed the fly-to lerp (~1.5 s at `1 - exp(-dt*5)`): 8000–9000 ms is
  comfortable for a 4-room scene.
- Keep `--enable-unsafe-swiftshader`: without a GPU, WebGL falls back to SwiftShader and a missing
  flag gives a black canvas that looks like a scene bug.
- Presets beat hand-picked coordinates: the app's own `focusRoom(i)` keeps framing consistent
  between captures, so a room that looks wrong is a scene bug rather than a camera guess.

## Computed-style probe — is the CSS applied at all?

A washed-out panel reads as "low contrast" but is often "the stylesheet never parsed" (e.g. the
block landed inside an HTML comment when the page was assembled). Measure, don't squint:

```js
// node probe: chrome --headless=new --remote-debugging-port=9411 <url>, then
// fetch http://127.0.0.1:9411/json/list, open pages[0].webSocketDebuggerUrl with the global
// WebSocket, and Runtime.evaluate the expression below with returnByValue:true.
(() => { const el = document.querySelector('.panel'); const cs = getComputedStyle(el);
  return { varValue: getComputedStyle(document.documentElement).getPropertyValue('--panel').trim(),
           bg: cs.backgroundColor, opacity: cs.opacity, filter: cs.backdropFilter };
})()
```

An empty custom property plus `backgroundColor: rgba(0,0,0,0)` means the CSS never applied. Note
that `getAnimations()` on an entrance animation reports a frozen `currentTime` under
`--virtual-time-budget`; that is the capture mode, not a broken animation.
