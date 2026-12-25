// Clicks through every part of the page the way a student would and checks each result:
// job chips, typing a job, search, every sort, filters, role types, US only, work style, show more,
// saving roles and the tracker, the apply kit, the scam check, resume paste, text and PDF upload,
// odd and hostile inputs, and every class year with every work authorization.
// Run on the app page: eval(await (await fetch('tests/features.js')).text()). Returns {checks, errors}.
(async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
  const errors = []; const onErr = e => errors.push(String(e.message || e.reason)); addEventListener('error', onErr); addEventListener('unhandledrejection', onErr);
  const checks = []; const ok = (name, pass, detail = '') => checks.push({name, ok: !!pass, detail: pass ? '' : String(detail).slice(0, 300)});
  const D = await (await fetch('internships.json', {cache: 'no-cache'})).json(); const byUrl = new Map(D.rows.map(r => [r[5], r]));
  const fire = (s, ev = 'change') => $(s).dispatchEvent(new Event(ev, {bubbles: true}));
  const setv = (s, v) => { const e = $(s); if (e.type === 'checkbox') e.checked = v; else e.value = v; };
  const cards = () => $$('#list .card').map(c => ({el: c, co: c.querySelector('.co').textContent, role: c.querySelector('.role').textContent,
    loc: c.querySelector('.loc').textContent, far: c.dataset.far === '1', r: byUrl.get(c.querySelector('.acts a').getAttribute('href')),
    tags: [...c.querySelectorAll('.tag')].map(t => t.textContent)}));
  const count = () => { const t = $('#count').textContent; return {local: +((t.match(/^(\d+)/) || [])[1] || 0), far: +((t.match(/plus (\d+)/) || [])[1] || 0), text: t}; };
  const reset = () => { setv('#field', ''); setv('#loc', ''); setv('#radius', 'metro'); setv('#remote', true); setv('#usonly', true); setv('#mode', 'any');
    setv('#kind', 'ic'); setv('#term', 'Summer 2027'); setv('#standing', 'so'); setv('#auth', 'cit'); setv('#resume', ''); setv('#q', ''); setv('#sort', 'match'); setv('#elig', true); setv('#myyear', false);
    $$('#cats input').forEach(c => c.checked = true); fire('#auth'); fire('#q', 'input'); };
  const ABROAD = {test: l => !/, [A-Z]{2}$/.test(l.trim()) && /\b(canada|uk|united kingdom|england|ireland|india|germany|france|netherlands|japan|singapore|australia|china|(?<!new )mexico|israel|poland|spain|switzerland|toronto|montreal|quebec|alberta|british columbia|london)\b/i.test(l)};
  location.hash = '#find'; await wait(50);

  // 1. first visit
  reset(); await wait(50);
  ok('page loads the role list', /open roles/.test($('#meta').textContent) && cards().length >= 20, $('#meta').textContent);
  ok('first page shows 40 roles and a Show more button', cards().length === 40 && !$('#more').classList.contains('hide'), cards().length);
  $('#more').click(); await wait(50);
  ok('Show more adds 40 more', cards().length === 80, cards().length);

  // 2. job chips
  const chip = $$('#quick button').find(b => b.dataset.q === 'finance'); chip.click(); await wait(50);
  ok('tapping a job chip fills the job box', $('#field').value === 'finance' && $$('#quick button.on').length === 1, $('#field').value);
  const fin = cards().slice(0, 10);
  ok('finance chip puts finance roles on top', fin.filter(c => /financ|fp&a|account|treasur|invest|banking|tax|audit|capital|wealth|valuation/i.test(c.role)).length >= 7, fin.map(c => c.role).join(' | '));
  $$('#quick button').find(b => b.dataset.q === 'finance').click(); await wait(50);
  ok('tapping the same chip again clears it', $('#field').value === '', $('#field').value);

  // 3. typing a job (the box waits for the person to stop typing)
  setv('#field', 'nursing'); fire('#field', 'input'); await wait(1500);
  ok('typing a job updates the list', /nurs|clinical|patient|health|care/i.test(cards().slice(0, 5).map(c => c.role).join(' ')), cards().slice(0, 5).map(c => c.role).join(' | '));
  ok('profile summary follows the job', /nursing/i.test($('#profSum').textContent), $('#profSum').textContent);
  const saved = JSON.parse(localStorage.getItem('scout-profile') || '{}');
  ok('profile is saved in the browser', saved.field === 'nursing', JSON.stringify(saved).slice(0, 120));
  reset(); await wait(50);

  // 4. search box
  setv('#q', 'amazon'); fire('#q', 'input'); await wait(50);
  ok('search keeps only matching roles', cards().length > 0 && cards().every(c => /amazon/i.test(c.co + ' ' + c.role + ' ' + c.r[2].join(' '))), cards().slice(0, 3).map(c => c.co).join(', '));
  setv('#q', 'zzqqxx nothing'); fire('#q', 'input'); await wait(50);
  ok('a search with no hits says so instead of breaking', cards().length === 0 && $('#list').textContent.trim().length > 0, $('#list').textContent.slice(0, 80));
  setv('#q', ''); fire('#q', 'input');

  // 5. every sort
  setv('#field', 'marketing'); fire('#auth'); await wait(50);
  for (const s of ['match', 'new', 'value', 'chance', 'co']) {
    setv('#sort', s); fire('#sort'); await wait(40);
    const c = cards();
    ok(`sort "${$('#sort').selectedOptions[0].text}" shows roles`, c.length > 0, s);
    if (s === 'co') { const n = c.filter(x => !x.far).map(x => x.co.toLowerCase()); ok('Company A to Z is in order', n.every((v, i) => !i || n[i - 1].localeCompare(v) <= 0), n.slice(0, 6).join(', ')); }
    if (s === 'value') { const L = {Standout: 4, Strong: 3, Solid: 2, Some: 1}; const v = c.filter(x => !x.far).map(x => L[x.el.querySelector('.rv b').textContent]); ok('Best for my resume puts the strongest first', v.every((x, i) => !i || v[i - 1] >= x), v.slice(0, 12).join(',')); }
    if (s === 'new') { const a = c.filter(x => !x.far).map(x => x.r[7] ?? 0); ok('Newest puts the newest first', a.every((x, i) => !i || +a[i - 1] <= +x || isNaN(+x)), a.slice(0, 8).join(',')); }
  }
  setv('#sort', 'match'); fire('#sort');

  // 6. every card has a working posting link and a resume value line
  const all = cards();
  ok('every posting link is https to a real posting', all.every(c => /^https:\/\//.test(c.el.querySelector('.acts a').href) && c.r), all.filter(c => !c.r).map(c => c.co).join(', '));
  ok('every role shows its value on a resume', all.every(c => /On your resume: (Standout|Strong|Solid|Some)/.test(c.el.querySelector('.rv')?.textContent || '')), '');

  // 7. role types
  const cats = $$('#cats input'); cats.forEach(c => c.checked = c.value === 'mkt'); fire('#cats'); await wait(50);
  ok('turning off role types hides them', cards().every(c => c.r[3] === 'mkt'), [...new Set(cards().map(c => c.r[3]))].join(','));
  $$('#cats input').forEach(c => c.checked = true); fire('#cats'); await wait(30);

  // 8. US only
  setv('#field', ''); setv('#usonly', false); fire('#usonly'); await wait(50);
  const withAbroad = count().local;
  setv('#usonly', true); fire('#usonly'); await wait(50);
  ok('US only hides roles abroad', count().local < withAbroad && cards().every(c => !c.r[2].every(l => ABROAD.test(l))), `${withAbroad} vs ${count().local}`);

  // 9. only roles I qualify for
  // look at one company that does not sponsor visas, so the hidden roles are on the first page
  const noVisa = D.rows.find(r => r[4].includes('n') && !/[cpg]/.test(r[4]) && r[2].some(l => /, [A-Z]{2}$/.test(l)));
  setv('#q', noVisa ? noVisa[0] : ''); setv('#auth', 'visa'); fire('#auth'); await wait(50); const hid = count().local;
  setv('#elig', false); fire('#elig'); await wait(50);
  ok('unticking "only roles I qualify for" shows the hidden ones with a reason', count().local > hid && /citizen|sponsor|green card/i.test($('#list').textContent), `${hid} vs ${count().local}`);
  setv('#elig', true); fire('#elig'); setv('#q', ''); fire('#q', 'input'); setv('#auth', 'cit'); fire('#auth');

  // 9b. top companies, startups, well known, and one company at a time
  const tier = c => (D.companies || {})[c.co] || {};
  const pick = async k => { $(`#who [data-who="${k}"]`).click(); await wait(50); };
  reset(); await wait(50);
  const everyone = count().local, front = cards().slice(0, 20);
  ok('the first page leads with top companies and startups', front.filter(c => tier(c).t === 3 || tier(c).hot).length >= 12, front.map(c => c.co).join(', '));
  ok('no company fills the first page', Math.max(...front.map(c => front.filter(d => d.co === c.co).length)) <= 4, front.map(c => c.co).join(', '));
  await pick('top'); ok('Top companies shows only those', cards().length > 0 && cards().every(c => tier(c).t === 3 || tier(c).hot) && count().local < everyone, cards().map(c => c.co).slice(0, 8).join(', '));
  await pick('startup'); ok('Startups shows only startups, each labelled', cards().length === 40 && cards().every(c => tier(c).s && c.tags.some(t => /^Startup/.test(t))), cards().map(c => c.co).slice(0, 8).join(', '));
  ok('the number on the button matches the list', +$('#who [data-who="startup"] small').textContent === count().local, $('#who').textContent + ' vs ' + count().text);
  await pick('known'); ok('Well known shows only well known employers', cards().length > 0 && cards().every(c => tier(c).t >= 2), cards().map(c => c.co).slice(0, 8).join(', '));
  ok('the choice is kept for the next visit', JSON.parse(localStorage.getItem('scout-profile') || '{}').who === 'known', '');
  await pick('all'); ok('All companies brings everyone back', count().local === everyone, `${count().local} vs ${everyone}`);
  const spot = $('#spot [data-co]'), spotCo = spot.dataset.co, spotN = +spot.querySelector('small').textContent; spot.click(); await wait(50);
  ok('tapping a company shows only its roles', cards().length > 0 && cards().every(c => c.co === spotCo) && count().local === spotN, `${spotCo} ${spotN}: ${count().text}`);
  $('#spot [aria-pressed="true"]').click(); await wait(50);
  ok('tapping it again shows everyone', count().local === everyone, `${count().local} vs ${everyone}`);
  setv('#loc', 'Indianapolis'); fire('#auth'); await wait(50);
  ok('Indiana is in the US', cards().filter(c => !c.far && /Indianapolis, IN/.test(c.loc)).length >= 3, count().text);
  reset(); await wait(50);

  // 10. work style and the remote box
  setv('#field', 'software engineering'); setv('#loc', 'Atlanta, GA'); setv('#remote', false); fire('#remote'); await wait(50);
  ok('with "include remote" off, nearby roles are not remote only', cards().filter(c => !c.far).every(c => !(c.r[2].every(l => /remote/i.test(l)))), '');
  setv('#remote', true); setv('#mode', 'r'); fire('#mode'); await wait(50);
  const rem = cards().filter(c => !c.far);
  ok('Remote only shows remote roles (or says it widened)', rem.every(c => c.tags.includes('Remote') || c.r[2].some(l => /remote/i.test(l))) || /other work styles|don't say|widen/i.test($('#count').textContent + $('#list').textContent), rem.slice(0, 4).map(c => c.loc).join(' | '));
  setv('#mode', 'h'); fire('#mode'); await wait(50);
  ok('Hybrid only shows hybrid first', cards().length > 0 && (cards()[0].tags.includes('Hybrid') || /say hybrid|don't say/.test($('#count').textContent)), cards()[0]?.tags.join(','));
  setv('#mode', 'any'); fire('#mode');

  // 11. saving roles and the tracker
  for (const id of Object.keys(JSON.parse(localStorage.getItem('scout-saved') || '{}'))) {}
  const first = cards()[0]; first.el.querySelector('[data-act="save"]').click(); await wait(50);
  location.hash = '#tracker'; await wait(80);
  const row = $$('#tbody tr').find(tr => tr.textContent.includes(first.co));
  ok('Save puts the role in My applications', !!row && !$('#v-tracker').classList.contains('hide'), $$('#tbody tr').length);
  if (row) {
    const sel = row.querySelector('select[data-f="status"]'); sel.value = 'Applied'; sel.dispatchEvent(new Event('change', {bubbles: true})); await wait(50);
    const row2 = $$('#tbody tr').find(tr => tr.textContent.includes(first.co));
    ok('marking Applied fills in today\'s date', /\d+\/\d+\/\d{4}/.test(row2.querySelector('[data-f="applied"]').value), row2.querySelector('[data-f="applied"]').value);
    const n = row2.querySelector('[data-f="notes"]'); n.value = 'Emailed recruiter'; n.dispatchEvent(new Event('change', {bubbles: true})); await wait(50);
    const st = JSON.parse(localStorage.getItem('scout-saved') || '{}');
    ok('tracker notes are kept', Object.values(st).some(v => v.notes === 'Emailed recruiter' && v.status === 'Applied'), JSON.stringify(st).slice(0, 160));
    ok('tracker counts update', /1\s*Applied/.test($('#stats').textContent.replace(/\s+/g, ' ')) || /1Applied/.test($('#stats').textContent), $('#stats').textContent);
    $$('#tbody tr').find(tr => tr.textContent.includes(first.co)).querySelector('[data-del]').click(); await wait(50);
    ok('Remove takes it off the list', !$$('#tbody tr').some(tr => tr.textContent.includes(first.co)), '');
  }
  location.hash = '#find'; await wait(80);
  ok('going back to Find roles shows the list', !$('#v-find').classList.contains('hide') && cards().length > 0, '');

  // 12. apply kit opens and closes
  const kc = cards()[0]; kc.el.querySelector('[data-act="ask"]').click(); await wait(50);
  const open = $('#list .card .ask');
  ok('Apply kit opens with the next step', !!open && /API key|Claude|Job description/i.test(open.textContent), open ? open.textContent.slice(0, 80) : 'nothing opened');
  $('#list .card [data-act="ask"]').click(); await wait(50);
  ok('Apply kit closes again', !$('#list .card .ask'), '');

  // 13. scam check
  location.hash = '#scam'; await wait(60);
  setv('#msg', ''); $('#scan').click(); ok('scam check with nothing pasted asks for a message', /Paste a message/i.test($('#scanOut').textContent), $('#scanOut').textContent);
  setv('#msg', 'Congratulations, you have been selected without an interview! We will mail you a check to buy your laptop from our vendor. Reply on Telegram within 24 hours. hr.dept@gmail.com');
  $('#scan').click(); ok('scam check catches a typical fake offer', +(($('#scanOut').textContent.match(/(\d+) red flag/) || [])[1] || 0) >= 4, $('#scanOut').textContent.slice(0, 120));
  setv('#msg', 'Hi Sam, thanks for applying to the Summer 2027 Finance Intern role at Cummins. Please pick a time for a 30 minute video interview with the team using the link in our careers portal.');
  $('#scan').click(); ok('scam check does not flag a normal recruiter note', /No common red flags/.test($('#scanOut').textContent), $('#scanOut').textContent.slice(0, 120));
  location.hash = '#find'; await wait(60);

  // 14. resume paste, then text and PDF upload
  setv('#field', 'finance'); setv('#loc', 'Atlanta, GA');
  setv('#resume', 'Jordan Sample\nB.S. Finance, Georgia State University, 2029\nSkills: Excel, SQL, Python, financial modeling, PowerPoint\nTreasurer of the investment club, built valuation models');
  fire('#resume', 'input'); await wait(650);
  ok('pasting a resume lists the skills found', $$('#skills span').length >= 3, $('#skills').textContent);
  ok('pasting a resume scores each role', cards().slice(0, 5).every(c => /\d/.test(c.el.querySelector('.score').textContent)), cards()[0]?.el.querySelector('.score').textContent);
  const upload = async (file) => { const dt = new DataTransfer(); dt.items.add(file); $('#file').files = dt.files; fire('#file'); for (let i = 0; i < 40; i++) { await wait(100); if (!/Reading your file/.test($('#skills').textContent)) break; } };
  setv('#resume', ''); await upload(new File(['Riley Test\nMarketing major\nSkills: Canva, social media, Excel, copywriting'], 'resume.txt', {type: 'text/plain'}));
  ok('uploading a text resume fills the resume box', /Riley Test/.test($('#resume').value), $('#resume').value.slice(0, 60));
  setv('#resume', '');
  const pdf = await (await fetch('tests/fixtures/sample_resume.pdf')).blob();
  await upload(new File([pdf], 'resume.pdf', {type: 'application/pdf'}));
  ok('uploading a PDF resume reads its text', /Jordan Sample/.test($('#resume').value) && /financial modeling/i.test($('#resume').value), $('#resume').value.slice(0, 80) || $('#skills').textContent);
  await upload(new File(['%PDF-1.4 broken'], 'broken.pdf', {type: 'application/pdf'}));
  ok('a broken PDF gives a clear message instead of breaking', /Could not read|Paste the text/i.test($('#skills').textContent) || /Jordan/.test($('#resume').value), $('#skills').textContent);

  // 15. hostile and odd inputs
  window.__xss = 0; const before = errors.length;
  for (const v of ['<img src=x onerror="window.__xss=1">', '"><script>window.__xss=1</script>', 'a'.repeat(5000), '🚀 finance 💰', '   ', 'C++', '(marketing', 'R&D', 'ü', '\\d+[']) {
    setv('#field', v); setv('#loc', v); setv('#q', v.slice(0, 50)); fire('#auth'); fire('#q', 'input'); await wait(20);
  }
  await wait(100);
  ok('typed text never runs as code on the page', window.__xss === 0 && !document.querySelector('#list img[src="x"]'), '');
  ok('odd inputs (symbols, emoji, very long text) cause no errors', errors.length === before, errors.slice(before).join('; '));
  reset(); await wait(50);

  // 16. the same search on Handshake, LinkedIn, Indeed, USAJOBS and the field's own job site
  setv('#field', 'sports management'); setv('#loc', 'Chicago'); fire('#auth'); await wait(30);
  const al = $$('#also a').map(a => [a.textContent, a.href]);
  ok('links to the same search on Handshake, LinkedIn, Indeed and USAJOBS', ['Handshake', 'LinkedIn', 'Indeed', 'USAJOBS'].every(n => al.some(([t]) => t.startsWith(n))), al.map(a => a[0]).join(', '));
  ok('those links carry the job and the place', al.find(([t]) => t === 'LinkedIn')?.[1].includes('sports%20management') && /Chicago/.test(al.find(([t]) => t === 'LinkedIn')?.[1] || ''), al.find(([t]) => t === 'LinkedIn')?.[1]);
  ok('a sports major also gets the sports job site', al.some(([t]) => /TeamWork/.test(t)), al.map(a => a[0]).join(', '));
  ok('other site links open in a new tab and are https', $$('#also a').every(a => a.target === '_blank' && a.href.startsWith('https://')), '');

  // 17. every class year with every work authorization
  const GY = {ug: null, fr: [2030], so: [2029], jr: [2028], sr: [2027], ms: [2027, 2028], phd: null};
  const bad = [];
  for (const st of $$('#standing option').map(o => o.value)) for (const au of ['cit', 'pr', 'visa']) {
    setv('#field', 'engineering'); setv('#standing', st); setv('#auth', au); fire('#auth'); await wait(15);
    for (const c of cards().filter(c => !c.far)) {
      const f = c.r[4], gy = c.r[8] && c.r[8].gy;
      if (au !== 'cit' && f.includes('c')) bad.push(`${st}/${au}: citizens only role shown (${c.co})`);
      if (au === 'visa' && /[pn]/.test(f)) bad.push(`${st}/${au}: no sponsorship role shown (${c.co})`);
      if (gy && GY[st] && !gy.some(y => GY[st].includes(y))) bad.push(`${st}/${au}: wrong graduation year (${c.co} ${gy})`);
      if (f.includes('g') && !['ms', 'phd'].includes(st)) bad.push(`${st}/${au}: grad only role shown (${c.co})`);
    }
  }
  // 17b. type of job and term
  reset(); setv('#standing', 'ug'); fire('#auth'); await wait(20);
  const E = c => (c.r && c.r[8]) || {}, K = c => E(c).k || 'i', T = c => E(c).t || (E(c).ns ? [] : ['Summer 2027']);
  const choose = async (kind, term) => { setv('#kind', kind); setv('#term', term); fire('#kind'); await wait(20); return cards(); };
  const termChoices = $$('#term option').map(o => o.value), inData = t => D.rows.some(r => r[8] && (r[8].t || []).includes(t));
  ok('there are choices for type and term', $$('#kind option').length === 8 && ['Summer 2027', 'any', ...['Spring 2027', 'Fall 2027'].filter(inData)].every(t => termChoices.includes(t)), termChoices.join());
  let got = await choose('ic', 'Summer 2027');
  ok('it starts with summer internships and co-ops, no full time jobs', got.length === 40 && got.every(c => /[ic]/.test(K(c)) && (E(c).ns || T(c).includes('Summer 2027'))), got.filter(c => !/[ic]/.test(K(c))).map(c => c.role).join());
  for (const [k, word, tag] of [['c', 'co-ops', 'Co-op'], ['f', 'fellowships', 'Fellowship'], ['n', 'full time jobs', 'Full time'], ['p', 'part time', 'Part time']]) {
    got = await choose(k, 'any');
    ok(`${word}: shows only those, tagged, and the headline says so`, got.length > 0 && got.every(c => K(c).includes(k) && c.tags.some(t => t.startsWith(tag))) && $('#headline').textContent.toLowerCase().includes(word), `${got.length} ${$('#headline').textContent}`);
  }
  for (const t of termChoices.filter(t => / 2027$/.test(t) && !t.startsWith('Summer'))) {
    got = await choose('any', t);
    ok(`${t}: shows only roles for that term`, got.length > 0 && got.every(c => T(c).includes(t) && K(c) !== 'n') && $('#headline').textContent.includes(t), `${got.length} ${$('#headline').textContent}`);
  }
  await choose('n', 'any'); const off = $('#term').disabled; await choose('ic', 'any');
  ok('the term menu is off for full time jobs only', off && !$('#term').disabled, '');
  await choose('any', 'any'); const every = count().local; await choose('ic', 'Summer 2027');
  ok('every type and any term shows more than the usual list', every > count().local, `${every} against ${count().local}`);
  const SAID = [['marketing co-op', c => K(c).includes('c'), /^Marketing co-ops/], ['new grad software engineer', c => K(c) === 'n', /^Software engineer full time jobs/], ['fellowship', c => K(c).includes('f'), /fellowships$/]];
  if (termChoices.includes('Spring 2027')) SAID.push(['spring engineering internship', c => T(c).includes('Spring 2027'), /Spring 2027$/]);
  for (const [text, test, head] of SAID) {
    setv('#field', text); fire('#auth'); await wait(20); got = cards();
    ok(`typing "${text}" picks the type or term`, got.length > 0 && got.every(test) && head.test($('#headline').textContent) && /from what you typed/.test($('#fnote').textContent), `${got.length} ${$('#headline').textContent} | ${got.filter(c => !test(c)).slice(0, 2).map(c => c.role)}`);
  }

  // 18. class year buttons, the filter for postings that name my year, and the tags
  reset(); setv('#standing', 'ug'); fire('#auth'); await wait(20);
  ok('there is a button for every class year', $$('#years button').map(b => b.textContent).join() === "Any year,Freshman,Sophomore,Junior,Senior,Master's,PhD", $$('#years button').map(b => b.textContent).join());
  ok('any year does not offer the year filter', $('#myyearBox').classList.contains('hide'), '');
  for (const [k, d, y, word] of [['fr', '1', 2030, 'freshmen'], ['so', '2', 2029, 'sophomores'], ['jr', '3', 2028, 'juniors'], ['sr', '4', 2027, 'seniors']]) {
    $(`#years [data-year="${k}"]`).click(); await wait(20);
    const other = cards().filter(c => { const e = c.r[8] || {}; return e.gy ? !e.gy.includes(y) : e.cy && !(e.cy + (e.co || '')).includes(d); });
    ok(`${word}: the button sets the profile and hides roles for other years`, $('#standing').value === k && $(`#years [data-year="${k}"]`).getAttribute('aria-pressed') === 'true' && !other.length, other.slice(0, 3).map(c => c.co).join(', '));
    $('#myyear').click(); await wait(20);
    const only = cards(), said = +($('#myyearText').textContent.match(/\((\d+)\)/) || [])[1];
    const wrong = only.filter(c => { const e = c.r[8] || {}; return !(e.gy ? e.gy.includes(y) : (e.cy || '').includes(d)); });
    ok(`${word}: the filter shows only postings that name them, with a tag`, only.length > 0 && !wrong.length && only.length === Math.min(40, said) && $$('#list .card').every(c => c.textContent.includes(`Open to ${word}`)), `${only.length} cards, says ${said}, ${wrong.length} wrong`);
    ok(`${word}: the company buttons count the same roles`, +$('#who [data-who="all"] small').textContent === said, $('#who').textContent);
    $('#myyear').click(); await wait(10);
  }
  ok('every class year and work authorization only sees roles they can apply to', bad.length === 0, bad.slice(0, 6).join('; '));

  reset(); removeEventListener('error', onErr); removeEventListener('unhandledrejection', onErr);
  localStorage.removeItem('scout-saved');
  return {checks, errors};
})()
