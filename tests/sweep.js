// Every job in tests/personas.json crossed with 30 places typed the way people type them
// (ZIP codes, nicknames, college towns, states, lowercase), with class year and work
// authorization rotating. About 3,000 searches. Checks each one for errors, empty results,
// results that are not nearby, and off target top 10s.
// Run on the app page: eval(await (await fetch('tests/sweep.js')).text()). Returns {summary, byJob, byPlace}.
(async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const $ = s => document.querySelector(s);
  const P = await (await fetch('tests/personas.json', {cache: 'no-cache'})).json();
  const D = await (await fetch('internships.json', {cache: 'no-cache'})).json(); const byUrl = new Map(D.rows.map(r => [r[5], r]));
  const jobs = [...new Map(P.map(p => [p.job, p])).values()];
  const PLACES = ['Atlanta, GA', 'nyc', '30332', 'Bay Area', 'seattle', 'Boston, Massachusetts', 'Chicago', 'Austin TX', 'houston', 'Washington, DC',
    'Raleigh-Durham', 'Charlotte', 'Philly', 'Detroit', 'twin cities', 'Denver', 'Phoenix', 'Miami, FL 33101', 'Nashville', 'Columbus, OH',
    'St. Louis', 'Salt Lake City', 'Portland', 'Ithaca', 'Lubbock', 'Tuscaloosa', 'State College, PA', 'Georgia', 'Texas', ''];
  const STANDING = ['fr', 'so', 'jr', 'sr', 'ms'], AUTH = ['cit', 'pr', 'visa'];
  const errors = []; const onErr = e => errors.push(String(e.message || e.reason)); addEventListener('error', onErr); addEventListener('unhandledrejection', onErr);
  const setv = (s, v) => { const e = $(s); if (e.type === 'checkbox') e.checked = v; else e.value = v; };
  setv('#elig', true); setv('#q', ''); setv('#sort', 'match'); setv('#mode', 'any'); setv('#remote', true); setv('#usonly', true); setv('#resume', ''); setv('#radius', 'metro');
  for (const c of document.querySelectorAll('#cats input')) c.checked = true;
  const byJob = {}, byPlace = {}; let n = 0, empty = 0, notNear = 0, slow = 0, worst = 0; const emptyList = [], farList = [];
  const [part, parts] = globalThis.SWEEP || [0, 1]; // several browsers can each take a share of the jobs
  let k = 0;
  for (const [i, j] of jobs.entries()) for (const pl of PLACES) {
    if (i % parts !== part) { k++; continue; }
    const st = STANDING[k % 5], au = AUTH[(k >> 1) % 3]; k++;
    setv('#field', j.job); setv('#loc', pl); setv('#standing', st); setv('#auth', au);
    const t0 = performance.now(); $('#auth').dispatchEvent(new Event('change', {bubbles: true})); const ms = performance.now() - t0;
    worst = Math.max(worst, ms); if (ms > 250) slow++;
    const ct = $('#count').textContent; const local = +((ct.match(/^([\d,]+)/) || [])[1] || '0').toString().replace(/,/g, ''), far = +((ct.match(/plus (\d+)/) || [])[1] || 0);
    const cards = [...document.querySelectorAll('#list .card')].slice(0, 10).map(c => ({far: c.dataset.far === '1', r: byUrl.get(c.querySelector('.acts a').getAttribute('href')), role: c.querySelector('.role').textContent}));
    const want = new RegExp(j.want, 'i');
    const rel = cards.filter(c => want.test(c.role) || (j.cats || []).includes(c.r && c.r[3])).length;
    const P2 = resolvePlace(pl);
    let near = 0, localCards = 0;
    for (const c of cards.filter(c => !c.far && c.r)) { localCards++;
      const ok = P2.kind === 'any' || c.r[2].some(l => /remote/i.test(l) || (P2.states || []).some(s => new RegExp(`(,\\s*${s}$)|${({GA:'georgia',TX:'texas'})[s] || '^$'}`, 'i').test(l.trim())) || (P2.towns || []).some(t => l.toLowerCase().startsWith(t))) || (c.r[8] && c.r[8].m === 'r');
      if (ok) near++; }
    n++;
    if (!local && !far) { empty++; emptyList.push(`${j.job} @ ${pl || 'anywhere'}`); }
    if (localCards >= 3 && near / localCards < 0.7) { notNear++; farList.push(`${j.job} @ ${pl}: ${near}/${localCards}`); }
    (byJob[j.job] ||= {n: 0, rel: 0, empty: 0}); byJob[j.job].n++; byJob[j.job].rel += Math.min(rel, 10) / Math.max(1, Math.min(10, cards.length)); if (!local && !far) byJob[j.job].empty++;
    (byPlace[pl || 'anywhere'] ||= {n: 0, local: 0, empty: 0}); byPlace[pl || 'anywhere'].n++; byPlace[pl || 'anywhere'].local += local; if (!local && !far) byPlace[pl || 'anywhere'].empty++;
    if (k % 200 === 0) await wait(0);
  }
  removeEventListener('error', onErr); removeEventListener('unhandledrejection', onErr);
  for (const v of Object.values(byJob)) v.rel = +(10 * v.rel / v.n).toFixed(1);
  for (const v of Object.values(byPlace)) v.local = Math.round(v.local / v.n);
  const weakJobs = Object.entries(byJob).filter(([, v]) => v.rel < 6).sort((a, b) => a[1].rel - b[1].rel).map(([k, v]) => `${k} ${v.rel}/10`);
  return {summary: {searches: n, errors: [...new Set(errors)].slice(0, 5), empty, emptyList: emptyList.slice(0, 15), notNearby: notNear, notNearbyList: farList.slice(0, 15),
    slowSearches: slow, slowestMs: Math.round(worst), avgRelevantTop10: +(Object.values(byJob).reduce((a, v) => a + v.rel, 0) / Object.keys(byJob).length).toFixed(1), weakJobs},
    byJob, byPlace};
})()
