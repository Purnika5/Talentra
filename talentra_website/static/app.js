"use strict";
/* Talentra website. Every value from the database is added as text, never as HTML. */

const PAGES = [["candidate", "Candidate"], ["gig-worker", "Gig worker"], ["recruiter", "Recruiter"], ["employer", "Employer"], ["consultant", "Consultant"],
  ["college", "College"], ["account", "Account"], ["platform", "Platform"], ["smart-tools", "Smart tools"]];
const $ = id => document.getElementById(id);
const hero = $("hero"), main = $("main"), nav = $("nav"), found = $("found"), box = $("q");

function h(tag, props, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "class") e.className = v;
    else if (k === "style") e.style.cssText = v;
    else e.setAttribute(k, v === true ? "" : v);
  }
  e.append(...flat(kids));
  return e;
}

const flat = kids => kids.flat(9).filter(k => k !== null && k !== undefined && k !== false && k !== "").map(k => typeof k === "object" ? k : String(k));
/** Replace everything inside an element. */
const fill = (e, ...kids) => e.replaceChildren(...flat(kids));

// ---------- numbers and dates, written the Indian way ----------
const num = (v, d = 1) => v === null || v === undefined ? "–" : Number(v).toLocaleString("en-IN", { maximumFractionDigits: Math.abs(v) >= 1000 ? 0 : d });
const money = (v, cur = "INR") => v === null || v === undefined ? "–"
  : Number(v).toLocaleString("en-IN", { style: "currency", currency: cur || "INR", maximumFractionDigits: 0 });
const asDate = s => new Date(s.replace(" ", "T"));
const date = s => s ? asDate(s).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "–";
const time = s => s ? date(s) + ", " + asDate(s).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" }) : "–";
const plural = (n, one, many = one + "s") => `${num(n)} ${n === 1 ? one : many}`;
function cell(v) {
  if (v === null || v === undefined || v === "") return "–";
  if (typeof v === "number") return num(v, 2);
  if (typeof v !== "object") return v;
  return "money" in v ? money(v.money, v.cur) : "time" in v ? time(v.time) : date(v.date);
}
const isNumber = v => typeof v === "number" || (v && typeof v === "object" && "money" in v);

async function api(path, params, post) {
  let r;
  try {
    r = await fetch("/api/" + path + (params ? "?" + new URLSearchParams(params) : ""),
      post ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(post) } : undefined);
  } catch { throw new Error("The Talentra server is not running. Start start_website.bat again, then reload this page."); }
  const data = await r.json().catch(() => ({ error: "The server sent an answer that could not be read." }));
  if (!r.ok) throw new Error(data.error || "Something went wrong.");
  return data;
}

// ---------- building blocks ----------
const section = (title, note, ...kids) => h("section", {}, h("h2", {}, title), note && h("p", { class: "note" }, note), h("div", { class: "body" }, kids));
const empty = text => h("p", { class: "msg" }, text);

function barList(rows, { mark, share, format = v => num(v, 2) } = {}) {
  const top = Math.max(...rows.map(r => r[1]), 0);
  if (!top) return empty("Nothing here yet.");
  return h("div", { class: "bars" }, rows.map(([label, v]) => h("div", {},
    h("span", {}, label),
    h("span", { class: "b" + (mark && mark !== label ? " dim" : "") }, v > 0 && h("i", { style: `width:${(v / top * (share ? 42 : 62)).toFixed(1)}%` }), format(v),
      share && h("small", {}, num(v / share * 100) + "%")))));
}

function tableOf(cols, rows) {
  if (!rows.length) return empty("Nothing here yet.");
  const right = cols.map((_, i) => i > 0 && rows.some(r => isNumber(r[i])));
  return h("table", { class: "t" },
    h("thead", {}, h("tr", {}, cols.map((c, i) => h("th", { class: right[i] && "num" }, c)))),
    h("tbody", {}, rows.map(r => h("tr", {}, r.map((v, i) => h("td", { class: right[i] && "num", "data-l": cols[i] }, cell(v)))))));
}

function block(s) {
  let body;
  if (s.type === "bars") body = barList(s.rows, { mark: s.mark });
  else if (s.type === "table") body = tableOf(s.cols, s.rows);
  else if (s.type === "facts") body = s.rows.length ? h("dl", { class: "facts" }, s.rows.map(([a, b]) => [h("dt", {}, a), h("dd", {}, cell(b))])) : null;
  else body = s.items.length ? h("ul", { class: "chips" }, s.items.map(t => h("li", { class: "chip" }, t))) : empty("Nothing here yet.");
  const e = section(s.title, s.note, body);
  if (s.type === "table" && s.cols.length > 3) e.classList.add("wide");
  return e;
}

// ---------- comparing one person with the average ----------
function compare(m) {
  if (m.value === null || m.value === undefined) return { side: "none", text: "No number yet" };
  if (m.peer === null || m.peer === undefined) return { side: "none", text: "Average not ready" };
  if (!m.peer) return { side: m.value > 0 ? "ahead" : "same", ratio: m.value > 0 ? 2 : 1, text: m.value > 0 ? "Average is 0" : "About the same" };
  const r = m.value / m.peer;
  if (Math.abs(r - 1) < 0.03) return { side: "same", ratio: r, text: "About the same" };
  if (r > 1) return { side: "ahead", ratio: r, text: r >= 2 ? `${num(r)} times as much` : `${num((r - 1) * 100)}% more` };
  return { side: "behind", ratio: r, text: m.value <= 0 ? "None yet" : `${num((1 - r) * 100)}% less` };
}

function comparison(d) {
  const rows = d.metrics.map(m => {
    const c = compare(m), peer = m.peer === null || m.peer === undefined ? null : h("span", {}, `Average: ${num(m.peer, 2)}`);
    const words = h("div", { class: c.side === "ahead" ? "l" : "r" }, h("strong", {}, c.text), peer);
    const width = c.side === "ahead" ? Math.min(c.ratio - 1, 1) : c.side === "behind" ? Math.min(1 - c.ratio, 1) : 0;
    const bar = h("div", {}, h("div", { class: "fill", style: `width:${Math.max(width * 100, 2).toFixed(1)}%` }));
    return h("div", {},
      h("div", {}, h("b", {}, m.label), h("small", {}, m.hint)),
      h("div", { class: "num2" }, h("div", { class: "val" }, num(m.value, 2)), h("small", {}, m.value === null ? "" : m.unit)),
      h("div", { class: "track " + c.side }, c.side === "ahead" ? [words, bar] : c.side === "behind" ? [bar, words] : [h("div"), words]));
  });
  return h("section", {}, h("h2", {}, "Next to the average"),
    h("p", { class: "note" }, `The line in the middle is the average of all ${d.group}. A full bar means double the average or more, or nothing at all on the left.`),
    h("div", { class: "key", "aria-hidden": "true" }, h("span", { class: "b" }, "Behind"), h("span", { class: "a" }, "Ahead")),
    h("div", { class: "cmp" }, rows));
}

function headline(d) {
  const all = d.metrics.map(m => ({ m, c: compare(m) })).filter(x => x.c.ratio !== undefined && x.m.peer);
  const best = all.filter(x => x.c.side === "ahead").sort((a, b) => b.c.ratio - a.c.ratio)[0];
  const low = all.filter(x => x.c.side === "behind").sort((a, b) => a.c.ratio - b.c.ratio)[0];
  const x = best || low;
  if (!x) return all.length ? `${d.name} is close to the average` : d.name;
  const show = v => num(v) + (x.m.unit.startsWith("%") ? "%" : "");
  return `${d.name} is ${best ? "ahead" : "behind"} on ${x.m.label.toLowerCase()}: ${show(x.m.value)} against ${show(x.m.peer)}`;
}

// ---------- pages ----------
let turn = 0, waiting = null, last = null;          // `turn` drops answers that arrive after the person moved on

function setHero(title, lead, ...more) {
  fill(hero, h("h1", {}, title), lead ? h("p", { class: "lead" }, lead) : "", ...more);
}
const showError = err => fill(main, h("p", { class: "err", role: "alert" }, err.message));

async function person(role, id) {
  const me = ++turn, label = PAGES.find(p => p[0] === role)[1];
  waiting = null;
  if (!last || last !== role) { setHero(label, "Loading…"); fill(main); }
  last = role;
  let d;
  try { d = await api("page", id ? { role, id } : { role }); } catch (err) {
    if (me !== turn) return;
    setHero(label, "", h("div", { class: "score" }, h("button", { class: "ghost", onclick: () => person(role) }, "Show an example")));
    showError(err);
    if (/worked out/.test(err.message)) waiting = () => person(role, id);
    return;
  }
  if (me !== turn) return;
  if (!id) history.replaceState(null, "", `#${role}/${encodeURIComponent(d.id)}`);
  const ready = d.metrics.filter(m => compare(m).ratio !== undefined), ahead = ready.filter(m => compare(m).side === "ahead").length;
  const other = role === "college"
    ? h("select", { "aria-label": "College", onchange: e => { location.hash = "college/" + encodeURIComponent(e.target.value); } },
      d.options.map(o => h("option", { value: o, selected: o === d.name }, o)))
    : h("button", { class: "ghost", onclick: () => person(role) }, `Show another ${label.toLowerCase()}`);
  setHero(d.title || headline(d), d.about.replace(/\.$/, "") + (d.group_size ? `. Compared with ${num(d.group_size)} ${d.group}.` : "."),
    h("div", { class: "score" }, ready.length ? [h("span", { class: "dots", "aria-hidden": "true" }, ready.map((_, i) => h("i", { class: i < ahead && "on" }))),
      h("span", {}, `${ahead} of ${ready.length} numbers above average`)] : "", other));
  const blocks = d.sections.map(block);
  // two half-width blocks sit side by side; a lone one takes the full width
  let half = null;
  for (const b of blocks) {
    if (b.classList.contains("wide")) { if (half) half.classList.add("wide"); half = null; } else half = half ? null : b;
  }
  if (half) half.classList.add("wide");
  fill(main, d.metrics.length ? comparison(d) : "", h("div", { class: "pair" }, blocks));
  if (d.metrics.some(m => m.peer === null || m.peer === undefined)) waiting = () => person(role, d.id);
}

const STOPPED = { bad_password: "Wrong password", mfa_failed: "Second login step failed", account_locked: "Account locked", device_limit_reached: "Too many devices", unknown_account: "Unknown account" };
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

function monthChart(rows) {
  const top = Math.max(...rows.map(r => r[1])), name = k => `${MONTHS[k % 100 - 1]} ${Math.floor(k / 100)}`;
  const best = rows.find(r => r[1] === top), rest = `Busiest month: ${name(best[0])} with ${num(top)}`;
  const tip = h("p", { class: "tip", "aria-live": "polite" }, rest);
  const say = r => () => { tip.textContent = `${name(r[0])}: ${plural(r[1], "application")}`; };
  return [tip, h("div", { class: "cols", onmouseleave: () => { tip.textContent = rest; } },
    rows.map(r => h("button", { type: "button", "aria-label": `${name(r[0])}: ${num(r[1])}`, onmouseenter: say(r), onfocus: say(r), onclick: say(r) },
      h("i", { style: `height:${(r[1] / top * 100).toFixed(1)}%` })))),
  h("div", { class: "years", "aria-hidden": "true" }, rows.map((r, i) => h("span", {}, (r[0] % 100 === 1 || (i === 0 && r[0] % 100 < 9)) && i < rows.length - 3 ? Math.floor(r[0] / 100) : "")))];
}

async function platform() {
  const me = ++turn;
  waiting = null; last = "platform";
  setHero("Platform", "Loading…"); fill(main);
  let r;
  try { r = await api("platform"); } catch (err) { if (me === turn) showError(err); return; }
  if (me !== turn) return;
  const d = r.data;
  if (!d) {
    setHero("Platform", r.averages.errors.platform || "Adding up the whole database. This takes a few minutes the first time only, and the page fills in by itself.");
    waiting = platform;
    return;
  }
  const s = d.steps, start = s.applied || 0, open = Object.fromEntries(d.jobs).open || 0;
  const lower = t => (t.charAt(0).toUpperCase() + t.slice(1)).replaceAll("_", " ");
  const nice = rows => rows.map(([a, b]) => [lower(a), b]);
  if (start) setHero(`${num((s.joined || 0) / start * 100)} of every 100 applications end with a new job`, "All companies and candidates on Talentra together.");
  else setHero("Platform", "There are no applications in the database yet.");
  const steps = [["Applied", "applied"], ["Screening", "screening"], ["Shortlisted", "shortlisted"], ["Interview", "interview"], ["Offered", "offered"], ["Joined", "joined"]];
  fill(main, 
    h("section", { class: "big" }, [[d.people, "people"], [d.companies, "companies"], [open, "open jobs"], [start, "applications"]].map(([v, t]) => h("div", {}, h("b", {}, num(v)), h("span", {}, t)))),
    section("How far applications get", "Every application that reached each step, and its share of all applications.", barList(steps.map(([n, k]) => [n, s[k] || 0]), { share: start })),
    d.months.length ? section("Applications each month", "Point at a bar to see its month.", monthChart(d.months)) : "",
    h("div", { class: "pair" },
      section("Most wanted jobs", "Open jobs by role.", barList(d.roles)), section("Where the jobs are", "Open jobs by city.", barList(d.cities)),
      section("Jobs by status", "", barList(nice(d.jobs))), section("Gig requests by status", "", barList(nice(d.gigs))),
      section("Logins that were stopped", `By reason. The gig system also blocked ${plural(d.overlaps, "booking")} because the worker was already busy.`, barList(d.logins.map(([a, b]) => [STOPPED[a] || lower(a), b])))));
}

// ---------- smart tools ----------
const how = (...steps) => h("div", { class: "how" }, h("b", {}, "How to use"), h("ol", {}, steps.map(s => h("li", {}, s))));
const bold = t => h("b", {}, t);
const chipButton = (text, onclick) => h("button", { type: "button", class: "chip", onclick }, text);

/** Runs one request for a tool: button off, message while waiting, errors in place, late answers dropped. */
function runner(out, button) {
  let n = 0;
  return async (work, draw) => {
    const me = ++n;
    button.disabled = true;
    fill(out, empty("Checking the database…"));
    try { const d = await work(); if (me === n) draw(d); } catch (err) { if (me === n) fill(out, h("p", { class: "err", role: "alert" }, err.message)); }
    if (me === n) button.disabled = false;
  };
}

function jobCard(j) {
  const age = j.posted ? Math.max(0, Math.floor((Date.now() - asDate(j.posted)) / 864e5)) : null;
  const need = !j.exp || j.exp < 12 ? "Freshers welcome" : `Needs ${num(j.exp / 12)}+ years`;
  return h("article", { class: "job" },
    h("h3", {}, j.title, j.ver === "verified" && h("span", { class: "tag" }, "Verified company")),
    h("div", { class: "pay" }, j.lo === null ? h("small", {}, "Salary not shown") : [`${money(j.lo / 12, j.cur)} to ${money(j.hi / 12, j.cur)}`, h("small", {}, "a month")]),
    h("div", { class: "wide" }, h("a", { href: `#employer/${j.org_id}` }, j.org), j.city ? `, ${j.city}` : ""),
    h("div", { class: "meta wide" }, [j.work, j.emp, need, age !== null && `Posted ${plural(age, "day")} ago`, `${num(j.applied)} applied`, plural(j.openings, "opening"),
      j.closed && `Closing date was ${date(j.closes)}`].filter(Boolean).map(t => h("span", {}, t))),
    h("ul", { class: "chips wide" }, j.skills.map(([n, hit]) => h("li", { class: "chip" + (hit ? " on" : "") }, n))));
}

function jobSearch() {
  const input = h("input", { id: "job-q", "aria-label": "Job you want", value: "remote python job in pune above 10 lakh", maxlength: 200 });
  const go = h("button", { class: "go" }, "Search jobs"), out = h("div", { class: "out", "aria-live": "polite" }), run = runner(out, go);
  const search = () => {
    const q = input.value.trim();
    if (!q) { input.focus(); return; }
    run(() => api("jobs", { q }), d => {
      const list = h("div"), more = h("button", { class: "go plain", onclick: async () => {
        more.disabled = true;
        try { add((await api("jobs", { q, offset: list.children.length })).jobs); } catch (err) { more.before(h("p", { class: "err" }, err.message)); }
        more.disabled = false;
      } });
      const add = jobs => {
        list.append(...jobs.map(jobCard));
        const left = d.total - list.children.length;
        more.hidden = left <= 0 || !jobs.length;
        more.textContent = `Show ${Math.min(8, left)} more`;
      };
      const p = d.pay;
      fill(out, 
        h("ul", { class: "chips" }, h("li", {}, d.understood.length ? "Understood as:" : "No job, city, skill or salary was recognised, so these are all open jobs."),
          d.understood.map(t => h("li", { class: "chip on" }, t))),
        d.unknown.length ? h("p", { class: "note" }, `Left out, because Talentra has no match for it: ${d.unknown.join(", ")}`) : "",
        d.total ? h("p", { class: "sum" }, bold(plural(d.total, "open job")), ` at ${plural(d.companies, "company", "companies")}.`,
          p.n ? [" Typical pay ", bold(money(p.typical)), " a month", p.n > 3 ? `, most between ${money(p.low)} and ${money(p.high)}.` : "."] : "")
          : h("div", { class: "sum" }, h("p", {}, bold("No open job matches all of that.")),
            d.hints.length ? h("p", { class: "note" }, "Drop one of these and you get: ", d.hints.map(([l, n], i) => `${i ? "; " : ""}without “${l}” ${plural(n, "job")}`)) : h("p", { class: "note" }, "Try fewer words.")),
        list, more);
      add(d.jobs);
    });
  };
  const examples = ["fresher accountant in hyderabad", "developer bangalore above 60k", "senior data analyst in mumbai", "contract delivery driver under 40k", "lead data engineer gurgaon"];
  setTimeout(search);
  return h("section", {}, h("h2", {}, "Easy Job Search"),
    h("p", { class: "note" }, "Search jobs in your own words. Simple rules turn the words into filters: job, skill, city, level, job type, work from home, salary and experience."),
    how(["Type the job you want in normal words."], ["Click ", bold("Search jobs"), "."], [bold("Understood as"), " shows what the search understood."]),
    h("form", { class: "row", onsubmit: e => { e.preventDefault(); search(); } }, input, go),
    h("div", { class: "chips try" }, "Try:", examples.map(t => chipButton(t, () => { input.value = t; search(); }))), out);
}

const verdict = (d, ...more) => h("div", { class: "box " + d.level }, h("h3", {}, d.title), ...more);

function recruiterCheck() {
  const input = h("input", { id: "phone", type: "tel", inputmode: "tel", placeholder: "10-digit mobile number", "aria-label": "Mobile number", maxlength: 20 });
  const go = h("button", { class: "go" }, "Check"), out = h("div", { class: "out", "aria-live": "polite" }), run = runner(out, go);
  const draw = d => fill(out, verdict(d, h("ul", {}, d.reasons.map(r => h("li", {}, r))), d.org_id && h("p", { class: "try" }, h("a", { href: `#employer/${d.org_id}` }, `See ${d.org}`))));
  const example = kind => run(async () => {
    const e = await api("example-phone", { kind });
    if (!e.phone) throw new Error("The database has no example of this kind.");
    input.value = e.phone;
    return api("recruiter-check", { phone: e.phone });
  }, draw);
  return h("section", {}, h("h2", {}, "Recruiter Check"),
    h("p", { class: "note" }, "Is the person who called you about a job a real recruiter? This looks up their mobile number."),
    how(["Type the number, then click ", bold("Check"), "."], ["Or click an example. Each click picks a different number from the database."], ["Green means a real recruiter at a verified company. Yellow means be careful. Red means not a recruiter."]),
    h("form", { class: "row", onsubmit: e => { e.preventDefault(); run(() => api("recruiter-check", { phone: input.value }), draw); } }, input, go),
    h("div", { class: "chips try" }, "Examples:", [["recruiter", "A real recruiter"], ["unverified", "Company not verified"], ["consultant", "A consultant"], ["candidate", "A candidate"], ["unknown", "Not on Talentra"]]
      .map(([k, t]) => chipButton(t, () => example(k)))), out);
}

function salaryGuide() {
  const role = h("select", { id: "role", "aria-label": "Job" }), city = h("select", { id: "city", "aria-label": "City" });
  const go = h("button", { class: "go" }, "Show salaries"), out = h("div", { class: "out", "aria-live": "polite" }), run = runner(out, go);
  const show = () => run(() => api("salary", { role: role.value, ...(city.value && { city: city.value }) }), d => {
    if (d.error) throw new Error(d.error);
    if (!d.n) { fill(out, empty(`No open ${d.role} job in ${d.city} shows its salary. Try All of India.`)); return; }
    const m = v => money(v, d.cur), list = (title, rows) => [h("h3", { style: "margin:20px 0 6px" }, title), barList(rows.map(r => [r[0], r[1]]), { format: m })];
    fill(out, h("p", { class: "sum" }, bold(`${m(d.typical)} a month`), ` is the typical pay for ${d.role} in ${d.city}`, d.n > 3 ? `. Most jobs pay ${m(d.low)} to ${m(d.high)}.` : ".",
      ` Based on ${plural(d.n, "open job")}.`), list("By experience needed", d.levels), d.cities.length > 1 ? list("Cities that pay the most", d.cities) : "");
  });
  api("salary-lists").then(d => {
    role.append(...d.roles.map(r => h("option", { value: r.id }, r.name)));
    city.append(h("option", { value: "" }, "All of India"), ...d.cities.map(c => h("option", { value: c.id }, c.name)));
  }).catch(err => fill(out, h("p", { class: "err" }, err.message)));
  return h("section", {}, h("h2", {}, "Salary Guide"),
    h("p", { class: "note" }, "What open jobs pay each month, from job posts that show the salary."),
    how(["Pick a ", bold("job"), "."], ["Pick a ", bold("city"), ", or keep All of India."], ["See the usual pay, the pay for each experience level and the cities that pay the most."]),
    h("form", { class: "row", onsubmit: e => { e.preventDefault(); if (role.value) show(); } }, role, city, go), out);
}

function scamShield() {
  const text = h("textarea", { id: "scam", placeholder: "Paste the job message here", "aria-label": "Job message", maxlength: 5000 });
  const go = h("button", { class: "go", type: "button" }, "Check this job"), out = h("div", { class: "out", "aria-live": "polite" }), run = runner(out, go);
  const check = () => run(() => api("scam", null, { text: text.value }), d => fill(out, verdict(d,
    d.score !== null && [h("div", { class: "meter" }, h("i", { style: `width:${Math.max(d.score, 2)}%` })), h("p", {}, `Risk score: ${d.score} out of 100`)],
    d.reasons.length ? h("ul", { class: "why" }, d.reasons.map(r => h("li", {}, h("b", {}, `${r.title} (+${r.points})`), r.detail))) : "",
    d.checks.length ? [h("h3", { style: "margin-top:16px" }, "Checked in the database"), h("ul", { class: "why" }, d.checks.map(c => h("li", {}, h("b", {}, c.title), c.detail)))] : "")));
  const sample = kind => async () => {
    try {
      const d = await api("scam-sample", { kind });
      if (!d.text) throw new Error("The database has no open job to make an example from.");
      text.value = d.text; fill(out);
    } catch (err) { fill(out, h("p", { class: "err" }, err.message)); }
  };
  go.addEventListener("click", check);
  return h("section", {}, h("h2", {}, "Scam Shield"),
    h("p", { class: "note" }, "Checks a job message from WhatsApp, a website or an email. It looks for scam words, and checks the phone numbers, company names and pay against the Talentra database."),
    how(["Paste the message. Or click ", bold("Try a fake job"), " or ", bold("Try a real job"), " to get a made-up example."], ["Click ", bold("Check this job"), "."], ["Read the risk score and every reason for it."]),
    text, h("div", { class: "row" }, go, h("button", { class: "go plain", type: "button", onclick: sample("fake") }, "Try a fake job"), h("button", { class: "go plain", type: "button", onclick: sample("real") }, "Try a real job")),
    h("p", { class: "try" }, "These are fixed rules, so a clever scam can still pass. Never pay to get a job."), out);
}

function smartTools() {
  ++turn; waiting = null; last = "smart-tools";
  setHero("Find a real job, and spot the fake ones", "Four tools that check your question against the Talentra database.");
  fill(main, jobSearch(), h("div", { class: "pair" }, recruiterCheck(), salaryGuide()), scamShield());
}

// ---------- search box ----------
let searchTurn = 0;
const closeSearch = () => { ++searchTurn; found.hidden = true; };
$("search").addEventListener("submit", async e => {
  e.preventDefault();
  const q = box.value.trim(), me = ++searchTurn;
  found.hidden = false;
  if (q.length < 2) { fill(found, h("p", {}, "Type at least 2 letters of a name.")); return; }
  fill(found, h("p", {}, "Searching…"));
  try {
    const d = await api("search", { q });
    if (me !== searchTurn) return;
    fill(found, ...(d.results.length ? d.results.map(r => h("a", { href: `#${r.page}/${r.id}`, onclick: closeSearch }, h("small", {}, r.kind), h("b", {}, r.name), h("span", {}, r.sub || "")))
      : [h("p", {}, `Nobody and no company called “${q}”. Private profiles are not shown.`)]));
  } catch (err) { if (me === searchTurn) fill(found, h("p", {}, err.message)); }
});
document.addEventListener("click", e => { if (!$("search").contains(e.target)) closeSearch(); });
document.addEventListener("keydown", e => { if (e.key === "Escape") closeSearch(); });

// ---------- moving between pages ----------
nav.append(...PAGES.map(([k, t]) => h("a", { href: "#" + k, onclick: e => { if (location.hash === "#" + k) { e.preventDefault(); route(); } } }, t)));
$("skip").addEventListener("click", e => { e.preventDefault(); main.focus(); });

function route() {
  const [role, ...rest] = location.hash.slice(1).split("/");
  let id = rest.join("/");
  try { id = decodeURIComponent(id); } catch { id = ""; }
  const page = PAGES.find(p => p[0] === role) || PAGES[0];
  document.title = `${page[1]} | Talentra`;
  for (const a of nav.children) {
    const on = a.getAttribute("href") === "#" + page[0];
    if (on) { a.setAttribute("aria-current", "page"); nav.scrollLeft = a.offsetLeft - nav.offsetLeft - 60; } else a.removeAttribute("aria-current");
  }
  closeSearch();
  scrollTo(0, 0);
  if (page[0] === "platform") platform(); else if (page[0] === "smart-tools") smartTools(); else person(page[0], id);
}
addEventListener("hashchange", route);
route();

// ---------- averages are worked out in the background the first time ----------
let had = -1;
async function watch() {
  let s;
  try { s = await api("status"); } catch { setTimeout(watch, 15000); return; }
  const a = s.averages, n = a.ready.length;
  if (s.people) box.placeholder = `Search all ${num(s.people + (s.companies || 0))} people and companies`;
  $("foot").textContent = `Sample data from the MySQL database “${s.database}”. This site only reads the data and changes nothing.`
    + (a.running ? ` Averages are being worked out: ${n} of ${a.total} ready.` : "");
  if (n !== had) { if (had >= 0 && waiting) waiting(); had = n; }
  setTimeout(watch, a.running ? 3000 : 60000);
}
watch();
