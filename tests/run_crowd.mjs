// Sends a crowd of made up students through the real page for each of the 15 role types and says what went wrong.
//   node tests/run_crowd.mjs           2,000 students for each role type (30,000 in all, several minutes)
//   node tests/run_crowd.mjs 200       a smaller crowd
//   node tests/run_crowd.mjs 500 fin   one role type
//   SEED=2 node tests/run_crowd.mjs   different students
// Writes tests/last_crowd.json. Fails if the page is broken. Checks marked soft depend on which roles are open that day,
// so they are reported (NOTE) without failing.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {root, openApp, done} from './browser.mjs';

const each = +(process.argv[2] || 2000), only = process.argv[3] ? process.argv[3].split(',') : null;
const NAMES = {swe: 'Software', data: 'Data and AI', it: 'IT and security', pm: 'Product and design', hw: 'Hardware', eng: 'Engineering', fin: 'Finance and accounting', quant: 'Quant and trading', biz: 'Business', mkt: 'Marketing', sales: 'Sales', hr: 'People and HR', sci: 'Science and health', law: 'Legal', other: 'Other'};
const queue = Object.keys(NAMES).filter(c => !only || only.includes(c)), out = {};
const start = Date.now();
try {
  await Promise.all(Array.from({length: Math.min(queue.length, Math.max(2, os.cpus().length))}, async () => {
    const app = await openApp();
    for (let c; (c = queue.shift());) { await app.evaluate(`globalThis.CROWD = {cat: '${c}', each: ${each}, seed: ${+process.env.SEED || 1}}`); out[c] = await app.run('crowd.js'); }
  }));
} catch (err) { console.error(err); await done(2); }

const rows = Object.keys(NAMES).filter(c => out[c]).map(c => out[c]);
const sum = k => rows.reduce((a, x) => a + x[k], 0), pct = (a, b) => (100 * a / Math.max(1, b)).toFixed(1) + '%';
const n = sum('students');
const weak = rows.flatMap(x => Object.entries(x.byJob).filter(([, v]) => v < 7).map(([k, v]) => `${k} ${v}`));
const checks = [
  ['no page errors', rows.every(x => !x.errors.length), rows.flatMap(x => x.errors).join('; ')],
  ['nobody sees a role they cannot take or filtered out', sum('breaks') === 0, `${sum('breaks')} cards`],
  ['nearby roles are in the right state', sum('wrongPlace') + sum('abroad') < n * .01, `${sum('wrongPlace')} cards in another state, ${sum('abroad')} abroad`],
  ['every place is understood', sum('placeMisread') === 0, `${sum('placeMisread')} students`],
  ['a misspelled place is understood (95%)', sum('slipMisread') <= Math.max(1, sum('slipN') * .05), `${sum('slipMisread')} of ${sum('slipN')} students`],
  ['no role that fits is left out (under 1% of students)', sum('missedStudents') < n * .01, `${sum('missedStudents')} students, ${sum('missedRoles')} roles`, 'soft'],
  ['nobody gets an empty page when roles exist (under 0.5%)', sum('emptyBad') < n * .005, `${sum('emptyBad')} students`],
  ['no job typed scores under 7 of 10', !weak.length, weak.join(', '), 'soft'],
  ['a typing slip still finds roles (95%)', sum('typoEmpty') <= sum('typoN') * .05, `${sum('typoEmpty')} of ${sum('typoN')} got nothing`],
  ['top 10 on target in every role type (8 of 10)', rows.every(x => x.rel >= 8), rows.filter(x => x.rel < 8).map(x => `${NAMES[x.cat]} ${x.rel}`).join(', '), 'soft'],
  ['role type boxes hold the right roles (under 1% clearly another type)', sum('boxWrong') < sum('boxN') * .01, `${sum('boxWrong')} of ${sum('boxN')} cards`, 'soft'],
  ['typing an employer shows that employer', sum('firmWrong') === 0, `${sum('firmWrong')} of ${sum('firmN')} students`],
  ['every resume gets a score', sum('badScore') === 0, `${sum('badScore')} cards`],
];
const lines = [`## ${n.toLocaleString('en-US')} students, ${each.toLocaleString('en-US')} in each role type (${Math.round((Date.now() - start) / 1000)}s)`, '',
  '| Role type | On target, top 10 | Under 6 of 10 | Missed a role | Empty page | Not allowed | Wrong place |', '|---|---|---|---|---|---|---|',
  ...rows.map(x => `| ${NAMES[x.cat]} | ${x.rel} | ${pct(x.off, x.relN)} | ${pct(x.missedStudents, x.students)} | ${pct(x.emptyBad, x.students)} | ${x.breaks} | ${x.wrongPlace} |`), '',
  ...checks.map(([name, ok, why, soft]) => `- ${ok ? 'PASS' : soft ? 'NOTE' : 'FAIL'} ${name}${ok ? '' : `: ${why}`}`)];
console.log(lines.join('\n'));
fs.writeFileSync(path.join(root, 'tests', 'last_crowd.json'), JSON.stringify({when: new Date().toISOString(), students: n, checks: checks.map(([name, ok, why]) => ({name, ok, why: ok ? '' : why})), types: rows}, null, 1));
if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, lines.join('\n') + '\n');
await done(checks.every(c => c[1] || c[3]) ? 0 : 1);
