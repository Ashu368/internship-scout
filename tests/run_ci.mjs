// Runs the 100 test students (tests/personas.json) against the real page in headless Chrome
// and fails if the results get worse. No packages needed: Node 22 and Chrome.
//   node tests/run_ci.mjs            (uses $CHROME or finds Chrome)
// Writes tests/last_run.json and, on GitHub, a summary on the run's page.
import fs from 'node:fs';
import path from 'node:path';
import {root, openApp, done} from './browser.mjs';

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
