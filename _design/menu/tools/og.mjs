// Makes the link preview picture (1200x630) from the built site itself, so it always
// matches the menu: the top of the card on the tablecloth, the title, and the slice.
//
//   bundle exec jekyll build
//   (cd _site && python3 -m http.server 8792 --bind 127.0.0.1) &
//   node _design/menu/tools/og.mjs http://127.0.0.1:8792/ /tmp/og.png
//   then convert /tmp/og.png to assets/menu/og-menu.jpg
//
// Needs chromium on the PATH and Node 22 or newer. Nothing to install.
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const [url, out] = process.argv.slice(2);
const PORT = 9336;
// A 1000x525 window photographed at 1.2x gives 1200x630 with the type a fifth larger.
const VIEW = { width: 1000, height: 525, deviceScaleFactor: 1.2, mobile: false };
// What the preview changes about the page: less cloth above the card, a bigger title,
// a weaker glare so the name stays readable at thumbnail size, no caption (it would be
// cut by the bottom edge), and the dining room as a wide strip that keeps the plate in view.
const CSS = `
  .table { padding-top: 26px; }
  .head__name { font-size: 88px; }
  .card::after { opacity: 0.5; }
  .room__caption { display: none; }
  .room__frame { aspect-ratio: 4 / 1; }
  .room__frame img { object-position: 50% 76%; }
`;

const chrome = spawn('chromium', ['--headless=new', '--no-sandbox', '--hide-scrollbars',
  `--remote-debugging-port=${PORT}`, '--user-data-dir=' + mkdtempSync(join(tmpdir(), 'og-')), 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
try {
  let targets;
  for (let i = 0; i < 40; i++) { try { targets = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); break; } catch { await sleep(250); } }
  const ws = new WebSocket(targets.find((t) => t.type === 'page').webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener('open', r));
  let id = 0; const pending = new Map();
  ws.addEventListener('message', (m) => { const d = JSON.parse(m.data); if (d.id && pending.has(d.id)) { pending.get(d.id)(d.result ?? d.error); pending.delete(d.id); } });
  const send = (method, params = {}) => new Promise((r) => { pending.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
  await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', VIEW);
  await send('Page.navigate', { url });
  await sleep(2000);
  await send('Runtime.evaluate', { awaitPromise: true, expression: `(async () => {
    const style = document.createElement('style'); style.textContent = ${JSON.stringify(CSS)}; document.head.appendChild(style);
    await document.fonts.ready;
    await Promise.all([...document.querySelectorAll('.room__frame img.is-on')].map((i) => i.decode()));
  })()` });
  await sleep(600);
  const shot = await send('Page.captureScreenshot', { format: 'png' });
  writeFileSync(out, Buffer.from(shot.data, 'base64'));
  ws.close();
} finally {
  chrome.kill();
}
