// Opens the built game in a headless browser and exposes small helpers inside the page.
import { chromium } from 'playwright'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const root = path.resolve(import.meta.dirname, '../dist'); const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.woff2': 'font/woff2', '.mp3': 'audio/mpeg', '.svg': 'image/svg+xml' };
/** Serves dist/ below a sub path, the way GitHub Pages does. */
async function serve() {
  if (!fs.existsSync(path.join(root, 'index.html'))) throw new Error('Run "npm run build" first'); const missing = [];
  const s = http.createServer((q, r) => { let p = decodeURIComponent(new URL(q.url, 'http://x').pathname); if (!p.startsWith('/airport/')) { r.writeHead(404).end(); return; } p = path.join(root, p.slice(9) || 'index.html'); if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { missing.push(q.url); r.writeHead(404).end(); return; } r.writeHead(200, { 'content-type': TYPE[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); });
  await new Promise(ok => s.listen(0, ok)); return { url: `http://localhost:${s.address().port}/airport/`, missing, close: () => s.close() };
}
export async function open(query = 'shot=1&q=low&h=10', opts = {}) {
  const web = await serve(); const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const page = await browser.newPage({ viewport: { width: 480, height: 270 }, ...opts }); page.setDefaultTimeout(240000); const errors = []; page.on('pageerror', e => errors.push(String(e.stack || e))); page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  const t0 = Date.now(); await page.goto(web.url + '?' + query, { timeout: 240000 }); await page.waitForFunction('window.ready', null, { timeout: 240000 }); const loadMs = Date.now() - t0;
  await page.evaluate(() => {
    const g = window.game, P = g.player, I = g.input, Y = g.play; const T = window.T = { log: [] };
    T.run = (s, keys = [], yaw, fps = 30) => { I.keys = new Set(keys); if (yaw !== undefined) P.camYaw = yaw; for (let t = 0; t < s; t += 1 / fps) g.step(1 / fps, false); I.keys.clear(); };
    T.render = async (n = 1) => { for (let i = 0; i < n; i++) { g.step(.033); await new Promise(r => setTimeout(r, 0)); } };
    T.wait = ms => new Promise(r => setTimeout(r, ms)); T.at = (p, yaw = Math.PI) => P.place(p[0], p[1], p[2], yaw);
    /** Uses whatever the game offers to the player here; the label must match. */
    T.use = (re, settle = .2) => { Y.age = 1; T.run(settle); const l = Y.spot?.label || 'nothing'; if (!re.test(l)) throw new Error(`expected ${re}, was offered "${l}" at ${P.world.toArray().map(v => v.toFixed(1))}`); const s = Y.spot; Y.spot = null; s.act(); return l; };
    T.until = async (f, s, step = 1, fps = 12) => { for (let t = 0; t < s; t += step) { if (f()) return true; T.run(step, [], undefined, fps); await T.wait(5); } return !!f(); };
  });
  return { page, errors, missing: web.missing, loadMs, close: async () => { await browser.close(); web.close(); } };
}
