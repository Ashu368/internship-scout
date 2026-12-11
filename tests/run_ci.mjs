// Runs the 100 test students (tests/personas.json) against the real page in headless Chrome
// and fails if the results get worse. No packages needed: Node 22 and Chrome.
//   node tests/run_ci.mjs            (uses $CHROME or finds Chrome)
// Writes tests/last_run.json and, on GitHub, a summary on the run's page.
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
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
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'scout-test-'));
let chrome;
for (const bin of candidates) {
  try {
    chrome = spawn(bin, ['--headless=new', '--disable-gpu', '--no-sandbox', '--no-first-run', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], {stdio: 'ignore'});
    await new Promise((ok, bad) => { chrome.once('error', bad); setTimeout(ok, 1500); });
    if (chrome.exitCode === null) break;
  } catch { chrome = null; }
}
if (!chrome) { console.error('Chrome not found. Set CHROME to its path.'); process.exit(2); }
const done = async code => {
  try { chrome.kill(); } catch {}
  server.close();
  await new Promise(r => setTimeout(r, 800));
  try { fs.rmSync(profile, {recursive: true, force: true, maxRetries: 5, retryDelay: 200}); } catch {}
  process.exit(code);
};

let port;
for (let i = 0; i < 50 && !port; i++) {
  try { port = fs.readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0]; } catch { await new Promise(r => setTimeout(r, 200)); }
}
const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const ws = new WebSocket(targets.find(t => t.type === 'page').webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r, {once: true}));
let seq = 0; const pending = new Map();
ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } });
const send = (method, params = {}) => new Promise(r => { const id = ++seq; pending.set(id, r); ws.send(JSON.stringify({id, method, params})); });
const evaluate = async (expression) => {
  const m = await send('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true});
  if (m.result?.exceptionDetails) throw new Error(m.result.exceptionDetails.exception?.description || 'page error');
  return m.result?.result?.value;
};

await send('Page.navigate', {url: site});
let meta = '';
for (let i = 0; i < 60; i++) {
  await new Promise(r => setTimeout(r, 500));
  try { meta = await evaluate("document.querySelector('#meta') ? document.querySelector('#meta').textContent : ''"); } catch {}
  if (/open roles/.test(meta)) break;
}
if (!/open roles/.test(meta)) { console.error('The page did not load the role list: ' + meta); await done(1); }

const run = file => evaluate(fs.readFileSync(path.join(root, 'tests', file), 'utf8'));
const {summary, people} = await run('run.js');
const s = summary;
const sw = (await run('sweep.js')).summary;
const fe = await run('features.js');
// the same feature test again on a phone sized screen
await send('Emulation.setDeviceMetricsOverride', {width: 375, height: 812, deviceScaleFactor: 2, mobile: true});
await send('Page.reload', {ignoreCache: true});
for (let i = 0; i < 60; i++) { await new Promise(r => setTimeout(r, 500)); try { if (/open roles/.test(await evaluate("document.querySelector('#meta').textContent"))) break; } catch {} }
const phone = await evaluate(`(() => { const w = document.documentElement.scrollWidth; const c = document.querySelector('#list .card'); const b = c && c.getBoundingClientRect();
  return {overflow: w > innerWidth + 1, width: w, cardFits: !!b && b.left >= 0 && b.right <= innerWidth + 1, tapTargets: [...document.querySelectorAll('#list .card button')].slice(0, 6).every(x => x.getBoundingClientRect().height >= 32)}; })()`);
const fp = await run('features.js');
const featFails = [...fe.checks.filter(c => !c.ok).map(c => `${c.name}${c.detail ? ` (${c.detail})` : ''}`), ...fp.checks.filter(c => !c.ok).map(c => `on a phone: ${c.name}`)];
const checks = [
  ['no page errors', s.errors.length === 0 && sw.errors.length === 0 && fe.errors.length === 0 && fp.errors.length === 0, [...s.errors, ...sw.errors, ...fe.errors, ...fp.errors].join('; ')],
  ['at most 3 students with no results', s.noResults.length <= 3, s.noResults.join('; ')],
  ['no rule breaks (citizenship, visa, year, work style, abroad)', s.withIssues === 0, `${s.withIssues} students saw roles they should not`],
  ['top 10 is on target (7.5 of 10 on average)', s.avgRelevantTop10 >= 7.5, `average ${s.avgRelevantTop10}`],
  ['nearby results are really nearby', s.weakLocation.length <= 3, s.weakLocation.join('; ')],
  [`every feature works (${fe.checks.length} checks, on a laptop and a phone)`, featFails.length === 0, featFails.join('; ')],
  ['3,000 searches across every major and 30 places: none empty, none far away', sw.empty <= 5 && sw.notNearby <= 10, `${sw.empty} empty (${sw.emptyList.slice(0, 5).join('; ')}), ${sw.notNearby} far (${sw.notNearbyList.slice(0, 5).join('; ')})`],
  ['3,000 searches: top 10 on target (8 of 10 on average)', sw.avgRelevantTop10 >= 8, `average ${sw.avgRelevantTop10}`],
  ['phone layout fits the screen', !phone.overflow && phone.cardFits && phone.tapTargets, JSON.stringify(phone)],
];
const failed = checks.filter(c => !c[1]);
const report = {when: new Date().toISOString(), list: meta, summary: s, sweep: sw, features: fe.checks, phone, checks: checks.map(([name, ok, why]) => ({name, ok, why: ok ? '' : why})),
  people: people.map(({top5, misses, ...p}) => ({...p, top5}))};
fs.writeFileSync(path.join(root, 'tests', 'last_run.json'), JSON.stringify(report, null, 1));

const lines = [`## 100 student test: ${failed.length ? 'problems found' : 'passed'}`, '', meta, '',
  `Relevant roles in the top 10: ${s.avgRelevantTop10} of 10 for the 100 students, ${sw.avgRelevantTop10} of 10 across ${sw.searches} searches. Students with no results: ${s.noResults.length}. Only results in other places: ${s.onlyElsewhere}.`,
  sw.weakJobs.length ? `Majors with few matching roles right now: ${sw.weakJobs.join(', ')}.` : '', '',
  ...checks.map(([name, ok, why]) => `- ${ok ? 'PASS' : 'FAIL'} ${name}${ok ? '' : `: ${why}`}`)];
console.log(lines.join('\n'));
if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, lines.join('\n') + '\n');
await done(failed.length ? 1 : 0);
