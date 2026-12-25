// Runs the 100 test students in tests/personas.json through the real page, the way a person would
// fill in the profile, and grades what each one sees. Paste into the browser console on the app page,
// or load it with: await (await fetch('tests/run.js')).text() and eval it. Returns {summary, people}.
(async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const P = await (await fetch('tests/personas.json', {cache: 'no-cache'})).json();
  const D = await (await fetch('internships.json', {cache: 'no-cache'})).json();
  const byUrl = new Map(D.rows.map(r => [r[5], r]));
  const GY = {ug: null, fr: [2030], so: [2029], jr: [2028], sr: [2027], ms: [2027, 2028], phd: null};
  const ABROAD = {test: l => !/, [A-Z]{2}$/.test(l.trim()) && /\b(canada|uk|united kingdom|england|ireland|india|germany|france|netherlands|japan|singapore|australia|china|(?<!new )mexico|israel|poland|spain|switzerland|toronto|montreal|quebec|alberta|british columbia|london)\b/i.test(l)};
  const errors = []; const onErr = e => errors.push(String(e.message || e.reason)); addEventListener('error', onErr); addEventListener('unhandledrejection', onErr);
  const $ = s => document.querySelector(s);
  const setv = (s, v) => { const e = $(s); if (e.type === 'checkbox') e.checked = v; else e.value = v; };
  $('#elig').checked = true; $('#q').value = ''; $('#kind').value = 'ic'; $('#term').value = 'Summer 2027'; $('#sort').value = 'match';
  // what a first time visitor sees with nothing filled in
  const tier = r => { const c = (D.companies || {})[r[0]] || {}; return {top: c.t === 3 || !!c.hot, startup: !!c.s}; };
  for (const q of ['#field', '#loc', '#resume']) setv(q, ''); $('#auth').dispatchEvent(new Event('change', {bubbles: true})); await wait(30);
  const first = [...document.querySelectorAll('#list .card')].slice(0, 20).map(c => byUrl.get(c.querySelector('.acts a').getAttribute('href')));
  const topShare = first.filter(r => r && tier(r).top).length / 20;
  const people = [];
  for (const p of P) {
    setv('#field', p.job); setv('#loc', p.city); setv('#radius', p.radius); setv('#remote', true); setv('#usonly', true);
    setv('#mode', p.mode); setv('#standing', p.standing); setv('#auth', p.auth); setv('#resume', p.resume);
    for (const c of document.querySelectorAll('#cats input')) c.checked = true;
    const t0 = performance.now();
    $('#auth').dispatchEvent(new Event('change', {bubbles: true}));
    const ms = Math.round(performance.now() - t0);
    await wait(30);
    const ct = $('#count').textContent;
    const local = +((ct.match(/^(\d+)/) || [])[1] || 0), farN = +((ct.match(/plus (\d+)/) || [])[1] || 0), count = local + farN;
    const cards = [...document.querySelectorAll('#list .card')].map(c => {
      const href = c.querySelector('.acts a').getAttribute('href');
      return {co: c.querySelector('.co').textContent, role: c.querySelector('.role').textContent,
        far: c.dataset.far === '1', loc: c.querySelector('.loc').textContent, score: c.querySelector('.score').textContent.replace(/\s+/g, ' ').trim(), r: byUrl.get(href)};
    });
    const want = new RegExp(p.want, 'i');
    const near = p.near ? new RegExp(p.near, 'i') : null;
    const top10 = cards.slice(0, 10), top20 = cards.slice(0, 20);
    const rel = top10.filter(x => want.test(x.role)).length;
    const relCat = top10.filter(x => want.test(x.role) || p.cats.includes(x.r && x.r[3])).length;
    const isRemote = x => /remote/i.test(x.loc) || (x.r && x.r[8] && x.r[8].m === 'r');
    const localTop = cards.filter(x => !x.far).slice(0, 20);
    const nearN = near ? localTop.filter(x => x.r && (x.r[2].some(l => near.test(l)) || isRemote(x))).length : localTop.length;
    const farOk = cards.filter(x => x.far).slice(0, 10).filter(x => want.test(x.role)).length;
    const issues = [];
    for (const x of cards) {
      const r = x.r; if (!r) { issues.push('card not in data: ' + x.co); continue; }
      const f = r[4];
      if (f.includes('c') && p.auth !== 'cit') issues.push(`citizens only role shown: ${x.co} | ${x.role}`);
      if (f.includes('p') && p.auth === 'visa') issues.push(`citizens and green card role shown to visa holder: ${x.co} | ${x.role}`);
      if (f.includes('n') && p.auth === 'visa') issues.push(`no sponsorship role shown: ${x.co} | ${x.role}`);
      const gy = r[8] && r[8].gy, mine = GY[p.standing];
      if (gy && gy.length && mine && !mine.some(y => gy.includes(y))) issues.push(`wrong grad year shown: ${x.co} | ${x.role} (${gy})`);
      const m = (r[8] && r[8].m) || (r[2].some(l => /remote/i.test(l)) ? 'r' : '');
      const ok = p.mode === 'any' || (p.mode === 'hr' ? m === 'h' || m === 'r' : m === p.mode) || (!m && p.mode !== 'r');
      if (!ok && !x.far) issues.push(`wrong work style shown: ${x.co} | ${x.role} (${m || 'not stated'})`);
      if (r[2].every(l => ABROAD.test(l))) issues.push(`role abroad shown: ${x.co} | ${r[2].join('; ')}`);
      if ((f.includes('g') || /\b(phd|master'?s|mba)\b/i.test(r[1])) && !['ms', 'phd'].includes(p.standing)) issues.push(`grad only role shown: ${x.co} | ${x.role}`);
    }
    const headline = $('#headline').textContent;
    const empty = !!document.querySelector('#list .empty');
    people.push({id: p.id, job: p.job, city: p.city, standing: p.standing, auth: p.auth, mode: p.mode, resume: !!p.resume,
      count, local, far: farN, ms, rel, relCat, near: nearN, top: localTop.length, farOk, note: $('#fnote') ? $('#fnote').textContent : '', empty, headline, hidden: $('#count').textContent.replace(/^\d+ roles? ?·? ?/, ''),
      issues: [...new Set(issues)].slice(0, 6), top5: top10.slice(0, 5).map(x => `${x.co} | ${x.role} | ${x.loc.split(' · ')[0]}${p.resume ? ' | ' + x.score : ''}`),
      misses: top10.filter(x => !want.test(x.role)).map(x => `${x.co} | ${x.role}`)});
  }
  removeEventListener('error', onErr); removeEventListener('unhandledrejection', onErr);
  const n = people.length, avg = k => Math.round(people.reduce((a, x) => a + x[k], 0) / n * 10) / 10;
  const summary = {
    people: n, errors,
    noResults: people.filter(x => x.count === 0).map(x => `${x.id} ${x.job} @ ${x.city || 'anywhere'} (${x.mode})`),
    fewResults: people.filter(x => x.count > 0 && x.count < 5).map(x => `${x.id} ${x.job} @ ${x.city || 'anywhere'} (${x.mode}): ${x.count}`),
    avgRelevantTop10: avg('rel'), avgRelevantTop10WithType: avg('relCat'),
    weakRelevance: people.filter(x => x.top >= 5 && x.rel < 6).map(x => `${x.id} ${x.job}: ${x.rel}/10`),
    onlyElsewhere: people.filter(x => x.local === 0 && x.far > 0).length,
    weakLocation: people.filter(x => x.city && x.top >= 3 && x.near / x.top < 0.8).map(x => `${x.id} ${x.job} @ ${x.city}: ${x.near}/${x.top} near`),
    withIssues: people.filter(x => x.issues.length).length,
    topShare, topRoles: D.rows.filter(r => tier(r).top).length, startupRoles: D.rows.filter(r => tier(r).startup).length,
    slowestMs: Math.max(...people.map(x => x.ms)),
  };
  localStorage.removeItem('scout-profile');
  return {summary, people};
})()
