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
const sleep = ms => new Promise(r => setTimeout(r, ms));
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
async function done(code) {
  for (const {proc} of browsers) try { proc.kill(); } catch {}
  server.close();
  await sleep(800);
  for (const {profile} of browsers) try { fs.rmSync(profile, {recursive: true, force: true, maxRetries: 5, retryDelay: 200}); } catch {}
  process.exit(code);
}

// A fresh browser with the app open and the role list loaded.
async function openApp({phone = false} = {}) {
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

let meta, summary, people, fe, phone, fp;
const sweeps = [];
try {
  // several browsers at once, so no part can leave settings behind for another
  await Promise.all([
    openApp().then(async app => { meta = app.meta; ({summary, people} = await app.run('run.js')); }),
    ...[0, 1].map(i => openApp().then(async app => { await app.evaluate(`globalThis.SWEEP = [${i}, 2]`); sweeps[i] = await app.run('sweep.js'); })),
    openApp().then(async app => { fe = await app.run('features.js'); }),
    openApp({phone: true}).then(async app => {
      phone = await app.evaluate(`(() => { const w = document.documentElement.scrollWidth; const c = document.querySelector('#list .card'); const b = c && c.getBoundingClientRect();
        return {overflow: w > innerWidth + 1, width: w, cardFits: !!b && b.left >= 0 && b.right <= innerWidth + 1, tapTargets: [...document.querySelectorAll('#list .card button, #who button, #spot button')].slice(0, 30).every(x => x.getBoundingClientRect().height >= 32)}; })()`);
      fp = await app.run('features.js');
    }),
  ]);
} catch (err) { console.error(err); await done(2); }
const s = summary;
// the two halves of the sweep as one report
const sw = sweeps.map(x => x.summary).reduce((a, b) => ({searches: a.searches + b.searches, errors: [...a.errors, ...b.errors], empty: a.empty + b.empty, emptyList: [...a.emptyList, ...b.emptyList],
  notNearby: a.notNearby + b.notNearby, notNearbyList: [...a.notNearbyList, ...b.notNearbyList], slowSearches: a.slowSearches + b.slowSearches, slowestMs: Math.max(a.slowestMs, b.slowestMs)}));
const rel = sweeps.flatMap(x => Object.entries(x.byJob)).sort((a, b) => a[1].rel - b[1].rel);
sw.avgRelevantTop10 = +(rel.reduce((a, [, v]) => a + v.rel, 0) / rel.length).toFixed(1);
sw.weakJobs = rel.filter(([, v]) => v.rel < 6).map(([job, v]) => `${job} ${v.rel}/10`);
const featFails = [...fe.checks.filter(c => !c.ok).map(c => `${c.name}${c.detail ? ` (${c.detail})` : ''}`), ...fp.checks.filter(c => !c.ok).map(c => `on a phone: ${c.name}${c.detail ? ` (${c.detail})` : ''}`)];
const checks = [
  ['no page errors', s.errors.length === 0 && sw.errors.length === 0 && fe.errors.length === 0 && fp.errors.length === 0, [...s.errors, ...sw.errors, ...fe.errors, ...fp.errors].join('; ')],
  ['at most 3 students with no results', s.noResults.length <= 3, s.noResults.join('; ')],
  ['no rule breaks (citizenship, visa, year, work style, abroad)', s.withIssues === 0, `${s.withIssues} students saw roles they should not`],
  ['top 10 is on target (7.5 of 10 on average)', s.avgRelevantTop10 >= 7.5, `average ${s.avgRelevantTop10}`],
  ['nearby results are really nearby', s.weakLocation.length <= 3, s.weakLocation.join('; ')],
  ['top companies and startups are listed (Best match leads with them)', s.topShare >= 0.6 && s.topRoles >= 500 && s.startupRoles >= 300, `${Math.round(s.topShare * 100)}% of the first 20, ${s.topRoles} roles at top companies, ${s.startupRoles} at startups`],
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
