# Browser verification recipes for a redesign

Every snippet assumes a production build served locally (e.g. `:3001`) and Chrome available as
`/usr/bin/google-chrome`. Node 24 has a global `WebSocket`, so CDP needs no dependencies.

## Probe harness (copy-paste)

```js
import { spawn } from 'node:child_process';
const PORT = 9533, BASE = 'http://127.0.0.1:3001';
const chrome = spawn('/usr/bin/google-chrome', [
  '--headless=new', '--disable-gpu', '--hide-scrollbars',
  `--remote-debugging-port=${PORT}`, '--user-data-dir=/tmp/probe',
  '--window-size=1600,1200', 'about:blank',
], { stdio: 'ignore' });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let wsUrl;
for (let i = 0; i < 60; i++) {
  try {
    const list = (await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json())
      .filter((p) => p.type === 'page' && p.webSocketDebuggerUrl);
    if (list.length) { wsUrl = list[0].webSocketDebuggerUrl; break; }
  } catch {}
  await sleep(250);
}
const ws = new WebSocket(wsUrl);
await new Promise((r) => ws.addEventListener('open', r, { once: true }));
let id = 0; const pend = new Map();
ws.addEventListener('message', (e) => {
  const m = JSON.parse(e.data);
  if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); }
});
const send = (method, params = {}) => {
  const mid = ++id; ws.send(JSON.stringify({ id: mid, method, params }));
  return new Promise((r) => pend.set(mid, r));
};
const ev = async (expression) => (await send('Runtime.evaluate', {
  returnByValue: true, awaitPromise: true, expression,
})).result?.result?.value;
```

## Is the stylesheet alive?

```js
await ev(`JSON.stringify({
  panelVar: getComputedStyle(document.documentElement).getPropertyValue('--panel').trim(),
  panelBg: getComputedStyle(document.querySelector('.panel')).backgroundColor,
  opacity: getComputedStyle(document.querySelector('.panel')).opacity,
})`);
```

`--panel` empty and `panelBg` `rgba(0, 0, 0, 0)` means the CSS never applied — stop judging colours
and find the missing/inert import first.

## Is the font actually loaded?

```js
await ev(`(async () => {
  await document.fonts.ready;
  return JSON.stringify({
    h1: getComputedStyle(document.querySelector('h1')).fontFamily,
    check: document.fonts.check('600 24px "Golos Text"'),
    faces: [...document.fonts].map(f => ({ family: f.family, weight: f.weight, status: f.status })),
  });
})()`);
```

Cross-check with canvas: measure the same string in the declared family and in a deliberately bogus
family — identical widths mean the declared font resolved to a fallback.

## Mobile overflow sweep (320/360/390/420/768)

```js
await send('Emulation.setDeviceMetricsOverride', {
  width: 390, height: 900, deviceScaleFactor: 2, mobile: true,
});
await send('Page.navigate', { url: 'http://127.0.0.1:3001/price' });
await sleep(1600);
await ev(`(() => {
  const vw = innerWidth, wide = [];
  document.querySelectorAll('body *').forEach((el) => {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) return;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed') return;
    const scrolls = (cs.overflowX === 'auto' || cs.overflowX === 'scroll' || cs.overflowX === 'hidden')
      && el.scrollWidth > el.clientWidth + 2;
    if (scrolls) return;                 // элементы внутри намеренных скроллеров не дефект
    if (r.right > vw + 1.5) wide.push({ tag: el.tagName, cls: String(el.className).slice(0, 40), right: Math.round(r.right) });
  });
  return JSON.stringify({ vw, scrollW: document.documentElement.scrollWidth, overflows: wide.length, sample: wide.slice(0, 5) });
})()`);
```

Page-level `scrollWidth === innerWidth` on every page is the pass condition; elements flagged inside a
scroller are the table/TOC pattern working as intended. Also count fixed elements (`document.querySelectorAll('.fab')`) —
a floating action button 46 px wide covers that much of the right content column on every screen.

## Authenticated admin capture without a password

```js
import { readFileSync } from 'node:fs';
import { createHmac } from 'node:crypto';

const src = readFileSync('src/lib/admin-auth.ts', 'utf8');
const ctx = src.match(/TOKEN_CONTEXT\s*=\s*["'`]([^"'`]+)["'`]/)[1];
const token = createHmac('sha256', process.env.ADMIN_PASSWORD).update(ctx).digest('hex');

await send('Network.enable');
await send('Network.setCookie', { name: 'admin_token', value: token, domain: '127.0.0.1', path: '/' });
await send('Page.navigate', { url: 'http://127.0.0.1:3001/admin/products' });
```

The preview server must run with the same `ADMIN_PASSWORD` in its environment so it validates the
cookie. This keeps secrets out of forms and out of the transcript.

## Hover states: prove the recolour is gone

Reading the CSS is not proof — the legacy sheet can still win. Drive a real pointer:

```js
const probe = (sel) => ev(`(() => {
  const a = document.querySelector(${JSON.stringify(sel)});
  if (!a) return null;
  a.scrollIntoView({ block: 'center' });   // без этого наведение не случится
  const r = a.getBoundingClientRect(), s = getComputedStyle(a);
  return JSON.stringify({ x: Math.round(r.x + Math.min(r.width / 2, 60)),
    y: Math.round(r.y + r.height / 2), color: s.color, decoration: s.textDecorationLine,
    decoColor: s.textDecorationColor });
})()`);
await probe('.catcard__title a');
await sleep(400);
const before = JSON.parse(await probe('.catcard__title a'));
await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: before.x, y: before.y, button: 'none' });
await sleep(600);
const after = JSON.parse(await probe('.catcard__title a'));
// pass: before.color === after.color && after.decoration === 'underline'
```

Two ways this probe lies, both costing a false "fixed":

- **Coordinates outside the viewport.** `dispatchMouseEvent` at a `y` below the window height hovers
  nothing, so the "after" reading equals the "before" reading and a still-recolouring heading looks
  cured. Always `scrollIntoView({ block: 'center' })` and re-probe before dispatching.
- **A wrong selector returns `null` silently**, and `null.x` throws — or worse, an empty result reads as
  "nothing to fix". Assert the element exists on that exact route first; card class names differ between
  listing and detail pages.

## Who paints text in the brand colour

Decorative use of the accent is what makes a palette feel loud. List every leaf element whose computed
colour is the brand value and count the classes:

```js
await ev(`(() => {
  const target = 'rgb(85, 102, 63)';            // brand olive as computed
  const out = {};
  for (const el of document.querySelectorAll('body *')) {
    const s = getComputedStyle(el);
    if (s.color === target && !el.children.length && el.textContent.trim()) {
      const k = typeof el.className === 'string' && el.className ? '.' + el.className.split(' ')[0] : el.tagName;
      out[k] = (out[k] || 0) + 1;
    }
  }
  return Object.entries(out).sort((a, b) => b[1] - a[1]).slice(0, 12);
})()`);
```

A single numeric class (74 price cells) is the usual finding: move it to ink with weight plus
`tabular-nums`, keep the accent for links, buttons and active states.

## Viewport vs full-page screenshots

`Page.captureScreenshot` with `captureBeyondViewport: true` returns the whole document — good for
spotting layout holes, misleading for the app shell (a fixed-height sidebar stops after the first
screenful). Take both: viewport-sized for "how it looks", full-page for "is anything broken far down".

## Measure, do not eyeball

For any claim about clipping, alignment or spacing, read the numbers:

```js
await ev(`(() => {
  const w = document.querySelector('.prd-tablewrap');
  const cur = w.querySelector('.prd-specs__col--current');
  const wr = w.getBoundingClientRect(), cr = cur.getBoundingClientRect();
  return JSON.stringify({ wrap: Math.round(wr.width), scroll: w.scrollWidth,
    position: getComputedStyle(cur).position, visible: cr.right <= wr.right + 1 });
})()`);
```

Same for header alignment (`textAlign` of the header cell versus the value cells), row heights
(`getBoundingClientRect().height` against the text height) and grid orphans
(`getComputedStyle(grid).gridTemplateColumns`).

## Hit areas (tap targets) on mobile

A 17 px link looks normal in a capture and cannot be tapped. Run this at width 390–420 and fix the
anchors, not the font size:

```js
await ev(`(() => {
  const scope = document.querySelector('footer') || document.body;
  const small = [...scope.querySelectorAll('a')].map(a => {
    const r = a.getBoundingClientRect();
    return { t: a.textContent.trim().slice(0, 16), h: Math.round(r.height), w: Math.round(r.width) };
  }).filter(l => l.h < 24);
  return JSON.stringify({ total: scope.querySelectorAll('a').length, tooSmall: small.length, sample: small.slice(0, 6) });
})()`);
```

Target ≥ 32 px height on the anchor itself (`display: inline-flex; align-items: center; min-height:
32px; padding-block: 4px`); 24 px is the floor, and inline-flex keeps the extra height from dragging
neighbouring rows apart.
