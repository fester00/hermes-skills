// Screenshots at a given width against a production build served locally.
//   node shoot-page.mjs <port> <outDir> <width> <path> [path...]
// Width <= 480 enables mobile emulation (deviceScaleFactor 2, mobile: true).
// Prints one PNG path per line: <outDir>/<path>-<width>-full.png and -vp.png
//   -full  captureBeyondViewport (whole document; spots layout holes far down)
//   -vp    viewport only (how it actually looks; a fixed sidebar stops after one screenful)
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';

const [port, outDir, widthArg, ...paths] = process.argv.slice(2);
if (!port || !outDir || !widthArg || !paths.length) {
  console.error('usage: node shoot-page.mjs <port> <outDir> <width> <path> [path...]');
  process.exit(1);
}
const width = Number(widthArg);
const mobile = width <= 480;
const cdpPort = 9400 + (Number(port) % 100); // отдельный CDP-порт на каждый сервер
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

mkdirSync(outDir, { recursive: true });

const chrome = spawn('/usr/bin/google-chrome', [
  '--headless=new', '--disable-gpu', '--hide-scrollbars',
  `--remote-debugging-port=${cdpPort}`, `--user-data-dir=/tmp/shots-${cdpPort}`,
  `--window-size=${width},${mobile ? 900 : 1000}`, 'about:blank',
], { stdio: 'ignore' });

let wsUrl;
for (let i = 0; i < 60; i++) {
  try {
    const list = (await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json())
      .filter((p) => p.type === 'page' && p.webSocketDebuggerUrl);
    if (list.length) { wsUrl = list[0].webSocketDebuggerUrl; break; }
  } catch {}
  await sleep(250);
}
if (!wsUrl) { console.error('CDP не поднялся'); chrome.kill(); process.exit(1); }

const ws = new WebSocket(wsUrl);
await new Promise((r) => ws.addEventListener('open', r, { once: true }));
let id = 0;
const pend = new Map();
ws.addEventListener('message', (e) => {
  const m = JSON.parse(e.data);
  if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); }
});
const send = (method, params = {}) => {
  const mid = ++id;
  ws.send(JSON.stringify({ id: mid, method, params }));
  return new Promise((r) => pend.set(mid, r));
};

await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', {
  width, height: mobile ? 900 : 1000, deviceScaleFactor: mobile ? 2 : 1, mobile,
});

for (const p of paths) {
  await send('Page.navigate', { url: `http://127.0.0.1:${port}${p}` });
  await sleep(2500);
  const safe = p === '/' ? 'home' : p.replace(/^\//, '').replace(/[/?=&]/g, '-');
  for (const [suffix, beyond] of [['full', true], ['vp', false]]) {
    const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: beyond });
    const file = `${outDir}/${safe}-${width}-${suffix}.png`;
    writeFileSync(file, Buffer.from(shot.result.data, 'base64'));
    console.log(file);
  }
}

ws.close();
chrome.kill();
