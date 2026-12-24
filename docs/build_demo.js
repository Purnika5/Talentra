// Records the answers of a running Talentra website (small sample database) for the read-only demo in docs/demo.
// Usage: start the website with talentra_smoke, then: node build_demo.js <path of docs/demo> <path of talentra_website>
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [out, site] = process.argv.slice(2), B = 'http://127.0.0.1:8000/';
const people = JSON.parse(fs.readFileSync(path.join(site, '.demo.json'), 'utf8')).talentra_smoke, mail = r => people.find(p => p.role === r).email;
const ROLES = [['admin', mail('Super Admin'), 400], ['employer', mail('Employer and Account Admin'), 140], ['candidate', mail('Candidate'), 160], ['guest', null, 90]];
const key = u => { const x = new URL(u, B), q = [...x.searchParams].sort(); return x.pathname.replace(/^\/api\//, '') + (q.length ? '?' + new URLSearchParams(q) : ''); };
(async () => {
  const br = await chromium.launch();
  for (const [role, email, most] of ROLES) {
    const cx = await br.newContext({ viewport: { width: 1280, height: 900 } }), p = await cx.newPage(), get = {}, sql = {};
    if (email) { await p.goto(B); const s = await p.evaluate(async e => (await fetch('/api/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: e, password: 'TalentraDemo2026', end_oldest: true }) })).status, email); if (s !== 200) throw new Error(role + ' login ' + s); }
    p.on('response', async r => { if (r.request().method() === 'GET' && r.url().startsWith(B + 'api/') && r.ok()) { try { get[key(r.url())] = await r.json(); } catch { } } });
    await p.goto(B); await p.waitForTimeout(900);
    const ask = async u => { const d = await p.evaluate(async x => { const r = await fetch('/api/' + x); return r.ok ? r.json() : null; }, u); if (d) get[key('/api/' + u)] = d; };
    const seen = new Set(), todo = [''], kinds = {};
    while (todo.length && seen.size < most) {
      const h = todo.shift(), k = h.split('/')[0] + '/' + h.split('/').length; if (seen.has(h) || /^(login|register)/.test(h)) continue;
      kinds[k] = (kinds[k] || 0) + 1; if (kinds[k] > (k === 'tables/2' ? 0 : 25)) continue; seen.add(h);
      await p.evaluate(x => { location.hash = x; }, h); await p.waitForLoadState('networkidle').catch(() => { }); await p.waitForTimeout(60);
      for (const l of await p.evaluate(() => [...document.querySelectorAll('main a[href^="#"],nav a[href^="#"],header a[href^="#"]')].map(a => a.getAttribute('href').slice(1)))) if (l !== 'main') todo.push(l);
    }
    for (const l of ['hi', 'te']) await ask('words?lang=' + l);
    if (role === 'admin') {
      for (const t of get['schema-map'].tables) await ask('table-view?name=' + t.name);
      for (const r of get.lists.roles) await ask('simulator?role=' + r.id);
      for (const q of get.performance.rows) await ask('performance-run?id=' + q.id);
      const names = ['job_requirement', 'job_application', 'candidate_profile', 'organisation', 'gig_request', 'wallet_ledger', 'reference_code', 'agg_kpi_day', 'retention_rule', 'skill'];
      const list = [...get.kpis.rows.map(r => r.sql), get.kpis.source_sql, ...await p.evaluate(() => EXAMPLES.map(e => e[1])), await p.evaluate(() => sqlDraft), ...names.map(n => `SELECT *\nFROM ${n}\nLIMIT 100`)];
      for (const s of list) { const d = await p.evaluate(async x => { const r = await fetch('/api/sql-run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ sql: x }) }); return r.ok ? r.json() : null; }, s); if (d) sql[s.replace(/\s+/g, ' ').trim()] = d; }
    }
    await p.waitForTimeout(500);
    get.status = { ...get.status, database: 'talentra_smoke (demo)' };
    fs.writeFileSync(path.join(out, 'data', role + '.json'), JSON.stringify({ get, sql }));
    console.log(role, seen.size, 'pages,', Object.keys(get).length, 'answers,', Object.keys(sql).length, 'queries');
    await cx.close();
  }
  await br.close();
})();
