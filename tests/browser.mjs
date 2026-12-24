// Serves the app and opens it in headless Chrome for the test runners. No packages needed: Node 22 and Chrome.
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';

export const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const TYPES = {'.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.svg': 'image/svg+xml'};
const server = http.createServer((req, res) => {
  const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname).replace(/^\/+/, '') || 'index.html';
  const file = path.join(root, rel);
  if (!file.startsWith(root) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, {'content-type': TYPES[path.extname(file)] || 'application/octet-stream'});
  fs.createReadStream(file).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const site = `http://127.0.0.1:${server.address().port}/`;

const candidates = [process.env.CHROME, 'google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].filter(Boolean);
export const sleep = ms => new Promise(r => setTimeout(r, ms));
const browsers = [];

// Start one Chrome and wait until it says which port it listens on. A busy machine can take a while, so it gets time and a second try.
async function startChrome() {
  for (const bin of [...candidates, ...candidates]) {
    const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'scout-test-'));
    const proc = spawn(bin, ['--headless=new', '--disable-gpu', '--no-sandbox', '--no-first-run', '--disable-dev-shm-usage', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], {stdio: 'ignore'});
    let failed = false; proc.once('error', () => { failed = true; });
    browsers.push({proc, profile});
    for (let i = 0; i < 200 && !failed && proc.exitCode === null; i++) {
      await sleep(150);
      let port; try { port = fs.readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0]; } catch { continue; }
      try { const page = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'); if (page) return page.webSocketDebuggerUrl; } catch {}
    }
    proc.kill();
  }
  throw new Error('Chrome did not start. Set CHROME to its path.');
}
export async function done(code) {
  for (const {proc} of browsers) try { proc.kill(); } catch {}
  server.close();
  await sleep(800);
  for (const {profile} of browsers) try { fs.rmSync(profile, {recursive: true, force: true, maxRetries: 5, retryDelay: 200}); } catch {}
  process.exit(code);
}

// A fresh browser with the app open and the role list loaded.
export async function openApp({phone = false} = {}) {
  const ws = new WebSocket(await startChrome());
  await new Promise((r, bad) => { ws.addEventListener('open', r, {once: true}); ws.addEventListener('error', bad, {once: true}); });
  let seq = 0; const pending = new Map();
  ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } });
  const send = (method, params = {}) => new Promise(r => { const id = ++seq; pending.set(id, r); ws.send(JSON.stringify({id, method, params})); });
  const evaluate = async expression => {
    const m = await send('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true});
    if (m.result?.exceptionDetails) throw new Error(m.result.exceptionDetails.exception?.description || 'page error');
    return m.result?.result?.value;
  };
  if (phone) await send('Emulation.setDeviceMetricsOverride', {width: 375, height: 812, deviceScaleFactor: 2, mobile: true});
  await send('Page.navigate', {url: site});
  let meta = '';
  for (let i = 0; i < 80 && !/^\d+ open roles/.test(meta); i++) {
    await sleep(500);
    try { meta = await evaluate("document.querySelector('#meta') ? document.querySelector('#meta').textContent : ''"); } catch {}
  }
  if (!/^\d+ open roles/.test(meta)) throw new Error('The page did not load the role list: ' + meta);
  return {meta, evaluate, run: file => evaluate(fs.readFileSync(path.join(root, 'tests', file), 'utf8'))};
}
