// Run one DOM expression against a locally served production build and print JSON.
//   node measure-page.mjs <port> <width> <path> "<js-expression>"
// The expression must return a value; wrap multi-step work as (() => { ... })()
// Width <= 480 enables mobile emulation, so hit-area and overflow claims are measured
// on the breakpoint that actually matters.
import { spawn } from 'node:child_process';

const [port, widthArg, path, expr] = process.argv.slice(2);
if (!port || !widthArg || !path || !expr) {
  console.error('usage: node measure-page.mjs <port> <width> <path> "<js-expression>"');
  process.exit(1);
}
const width = Number(widthArg);
const mobile = width <= 480;
const cdpPort = 9500 + (Number(port) % 100);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const chrome = spawn('/usr/bin/google-chrome', [
  '--headless=new', '--disable-gpu', '--hide-scrollbars',
  `--remote-debugging-port=${cdpPort}`, `--user-data-dir=/tmp/measure-${cdpPort}`,
  `--window-size=${width},900`, 'about:blank',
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
  width, height: 900, deviceScaleFactor: 1, mobile,
});
await send('Page.navigate', { url: `http://127.0.0.1:${port}${path}` });
await sleep(2500);

const res = await send('Runtime.evaluate', {
  expression: expr, returnByValue: true, awaitPromise: true, userGesture: true,
});
if (res.result?.exceptionDetails) {
  console.error('ОШИБКА В ВЫРАЖЕНИИ:', res.result.exceptionDetails.text);
  process.exitCode = 1;
} else {
  console.log(JSON.stringify(res.result?.result?.value, null, 2));
}

ws.close();
chrome.kill();
