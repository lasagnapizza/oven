// Makes a picture of the top of the menu from the built site itself, so it always matches:
// the card on the tablecloth, the title, and the slice. Three kinds:
//
//   og       the link preview, 1200x630, for assets/menu/og-menu.jpg (the default)
//   kitchen  the link preview of /how-its-made/, 1200x630, for assets/kitchen/og-kitchen.jpg.
//            Give it that page's address, not the menu's.
//   banner   the picture at the top of the GitHub profile, 1700x961, with the caption
//            under the dining room, for profile/menu.jpg in lasagnapizza/.github
//
//   bundle exec jekyll build
//   (cd _site && python3 -m http.server 8792 --bind 127.0.0.1) &
//   node _design/menu/tools/og.mjs http://127.0.0.1:8792/ /tmp/og.png [og|kitchen|banner]
//   then convert /tmp/og.png to a JPEG at quality 84
//
// Needs chromium on the PATH and Node 22 or newer. Nothing to install.
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const [url, out, kind = 'og'] = process.argv.slice(2);
const PORT = 9336;
// What both pictures change about the page: less cloth above the card, a bigger title,
// a weaker glare so the name stays readable at thumbnail size, and the dining room as a
// wide strip that keeps the plate in view.
const SHARED = `
  .table { padding-top: 26px; }
  .head__name { font-size: 88px; }
  .card::after { opacity: 0.5; }
  .room__frame { aspect-ratio: 4 / 1; }
  .room__frame img { object-position: 50% 76%; }
`;
const KINDS = {
  // A 1000x525 window photographed at 1.2x gives 1200x630 with the type a fifth larger.
  // No caption: the bottom edge would cut it.
  og: { view: { width: 1000, height: 525, deviceScaleFactor: 1.2 }, css: SHARED + '.room__caption { display: none; }' },
  // The same window over the kitchen page. No way back to the menu, since nobody can press it,
  // and the first two photographs cut to one strip that ends where the dining room does.
  // The step names under them go too: the bottom edge would cut them in half.
  kitchen: { view: { width: 1000, height: 525, deviceScaleFactor: 1.2 }, css: SHARED + `
    .kitchen__back { display: none; }
    .kitchen__photo { height: 190px; }
    .kitchen img { height: 100%; object-fit: cover; }
    .kitchen li:nth-child(1) img { object-position: 50% 4%; }
    .kitchen li:nth-child(2) img { object-position: 50% 10%; }
    .kitchen h2, .kitchen p { visibility: hidden; }
  ` },
  // Forty pixels taller so the caption fits, and stops before the first course. GitHub shows
  // it 846px wide, so 1.7x keeps it sharp on a dense screen.
  banner: { view: { width: 1000, height: 565, deviceScaleFactor: 1.7 }, css: SHARED },
};
if (!url || !out || !KINDS[kind]) {
  console.error('usage: og.mjs <url of the built site> <out.png> [og|kitchen|banner]');
  process.exit(1);
}
const VIEW = { ...KINDS[kind].view, mobile: false };
const CSS = KINDS[kind].css;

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
    await Promise.all([...document.querySelectorAll('.room__frame img.is-on, .kitchen img:not([loading])')].map((i) => i.decode()));
  })()` });
  await sleep(600);
  const shot = await send('Page.captureScreenshot', { format: 'png' });
  writeFileSync(out, Buffer.from(shot.data, 'base64'));
  ws.close();
} finally {
  chrome.kill();
}
