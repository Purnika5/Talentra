"use strict";
/* Talentra website. Every value from the database is added as text, never as HTML. */

const $ = id => document.getElementById(id);
const hero = $("hero"), main = $("main"), nav = $("nav"), found = $("found"), box = $("q");
let words = {}, me = { perms: [], roles: [] }, lists = null;      // labels in the chosen language, who is signed in, and the fixed lists
/** The label in the person's language. Without a translation it stays English. */
const T = s => words[s] || s;
const can = (...p) => p.some(x => me.perms.includes(x));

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
/** An exact amount: paise and cents are shown when there are any. */
const cash = (v, cur = "INR") => { if (v === null || v === undefined) return "–"; const d = Number.isInteger(Number(v)) ? 0 : 2; return Number(v).toLocaleString("en-IN", { style: "currency", currency: cur || "INR", minimumFractionDigits: d, maximumFractionDigits: d }); };
/** The database holds UTC. Times are shown in the time zone of this computer; plain dates stay as they are. */
const asDate = s => new Date(s.length > 10 ? s.replace(" ", "T") + "Z" : s + "T00:00:00");
const date = s => s ? asDate(s).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "–";
const time = s => s ? date(s) + ", " + asDate(s).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" }) : "–";
const plural = (n, one, many = one + "s") => `${num(n)} ${n === 1 ? one : many}`;
function cell(v) {
  if (v === null || v === undefined || v === "") return "–";
  if (typeof v === "number") return num(v, 2);
  if (typeof v !== "object") return v;
  return "cash" in v ? cash(v.cash, v.cur) : "money" in v ? money(v.money, v.cur) : "time" in v ? time(v.time) : date(v.date);
}
const isNumber = v => typeof v === "number" || (v && typeof v === "object" && ("money" in v || "cash" in v));

async function api(path, params, post) {
  let r;
  try {
    r = await fetch("/api/" + path + (params ? "?" + new URLSearchParams(params) : ""),
      post ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(post) } : undefined);
  } catch { throw new Error("The Talentra server is not running. Start start_website.bat again, then reload this page."); }
  const data = await r.json().catch(() => ({ error: "The server sent an answer that could not be read." }));
  if (!r.ok) throw Object.assign(new Error(data.error || "Something went wrong."), { status: r.status, code: data.code, field: data.field });
  return data;
}
const post = (path, data = {}) => api(path, null, data);

// ---------- building blocks ----------
const section = (title, note, ...kids) => h("section", {}, h("h2", {}, T(title)), note && h("p", { class: "note" }, note), h("div", { class: "body" }, kids));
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
    h("thead", {}, h("tr", {}, cols.map((c, i) => h("th", { class: right[i] && "num" }, T(c))))),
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


let turn = 0, waiting = null;                       // `turn` drops answers that arrive after the person moved on

function setHero(title, lead, ...more) {
  fill(hero, h("h1", {}, title), lead ? h("p", { class: "lead" }, lead) : "", ...more);
}
const showError = err => fill(main, h("div", { class: "err", role: "alert" }, h("p", {}, err.message),
  err.status === 401 && h("p", {}, h("a", { href: "#login", onclick: () => { after = location.hash; } }, T("Log in")), " · ", h("a", { href: "#register" }, T("Register")))));
let after = null;                                   // where to go once the person has signed in

/** Draws one page: title at once, content when the answer is there. */
async function show(title, lead, get, draw) {
  const now = ++turn;
  waiting = null;
  setHero(T(title), lead); fill(main, empty(T("Loading…")));
  try { const d = await get(); if (now === turn) draw(d); } catch (err) { if (now === turn) showError(err); }
}

let toastTimer;
function say(text) {
  const t = $("toast");
  t.textContent = text; t.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, 5000);
}

// ---------- status words ----------
const STATUS = { applied: "Applied", screening: "Screening", shortlisted: "Shortlisted", interview: "Interview", offered: "Offered", joined: "Joined", rejected: "Not selected", withdrawn: "Withdrawn",
  draft: "Draft", open: "Open", on_hold: "Paused", closed: "Closed", filled: "Filled", requested: "Waiting", accepted: "Accepted", declined: "Declined", expired: "Expired", proposed: "Waiting",
  accepted_by_employer: "Accepted", rejected_by_employer: "Not taken", issued: "Waiting for an answer", in_progress: "In progress", completed: "Finished", cancelled: "Cancelled", scheduled: "Planned", no_show: "Missed",
  pending: "Waiting to be verified", verified: "Verified", resolved: "Answered", active: "Active", suspended: "Suspended", blocked: "Blocked", progressed: "Moved on", favourite: "Favourite", blacklist: "Blacklisted" };
const GOOD = ["joined", "accepted", "accepted_by_employer", "verified", "completed", "open", "active", "filled", "resolved", "shortlisted", "offered"], WEAK = ["rejected", "withdrawn", "declined", "expired", "cancelled", "closed", "rejected_by_employer", "suspended", "blocked", "blacklist", "no_show"];
const label = s => T(STATUS[s] || (s.charAt(0).toUpperCase() + s.slice(1)).replaceAll("_", " "));
const badge = s => s ? h("span", { class: "st " + (GOOD.includes(s) ? "ok" : WEAK.includes(s) ? "off" : "mid") }, label(s)) : "";
const pay = (lo, hi, cur) => lo === null || lo === undefined ? T("Not disclosed") : hi === null || hi === undefined || hi === lo ? cash(lo, cur) : `${cash(lo, cur)} – ${cash(hi, cur)}`;
const years = m => !m ? T("Fresher") : m < 12 ? `${m} months` : plural(Math.round(m / 1.2) / 10, "year");

// ---------- match score ----------
const fitTag = (score, text = `${score}% ${T("match")}`) => score === null || score === undefined ? "" : h("span", { class: "fit" + (score >= 70 ? "" : score >= 40 ? " some" : " low") }, text);
/** The parts of a score, and the skills that are there or missing. */
const fitDetails = m => [h("div", { class: "fits" }, m.parts.map(p => h("div", {}, h("b", {}, T(p.name)), h("i", { style: `--w:${p.share}%`, role: "img", "aria-label": `${p.share}%` }), h("small", {}, p.why)))),
  h("ul", { class: "chips" }, m.have.map(s => h("li", { class: "chip on" }, "✓ " + s)), m.lack.map(s => h("li", { class: "chip lack" }, `${T("Missing")}: ${s}`)))];

// ---------- forms ----------
let fieldId = 0;
/** One field: k key, l label, t type, o options as [value, text], r required, hint, max, val value, show(values) when to show it. */
function field(f) {
  const id = "f" + (++fieldId), err = h("small", { class: "bad", id: id + "e", hidden: true }), attrs = { id, name: f.k, maxlength: f.max, placeholder: f.ph, "aria-describedby": id + "e", autocomplete: f.auto };
  let input, get, picked = [];
  if (f.t === "textarea") input = h("textarea", { ...attrs, rows: f.rows || 5 });
  else if (f.t === "select") input = h("select", attrs, [f.r && f.val !== undefined && f.val !== null ? "" : h("option", { value: "" }, f.any || T("Choose…")), f.o.map(([v, t]) => h("option", { value: v }, t))]);
  else if (f.t === "tags") {
    const chips = h("span", { class: "chips" });
    const draw = () => fill(chips, picked.map(v => h("button", { type: "button", class: "chip on", "aria-label": "Remove " + f.o.find(o => o[0] === v)?.[1], onclick: () => { picked = picked.filter(x => x !== v); draw(); } }, f.o.find(o => o[0] === v)?.[1] || "?", " ×")));
    input = h("select", { ...attrs, onchange: () => { const v = Number(input.value); if (v && !picked.includes(v)) picked.push(v); input.value = ""; draw(); } }, h("option", { value: "" }, T("Add…")), f.o.map(([v, t]) => h("option", { value: v }, t)));
    picked = [...(f.val || [])]; draw();
    get = () => picked;
    const e = h("div", { class: "field wide" }, h("label", { for: id }, T(f.l)), input, chips, f.hint && h("small", {}, f.hint), err);
    return { f, e, get, input, err };
  } else input = h("input", { ...attrs, type: f.t === "money" ? "text" : f.t || "text", inputmode: f.t === "money" ? "decimal" : undefined, min: f.min, max: f.top });
  const v = f.val;
  if (f.t === "checkbox") { input.checked = !!v; get = () => input.checked; }
  else {
    if (v !== undefined && v !== null) input.value = v;
    get = f.t === "datetime-local" ? () => input.value ? new Date(input.value).toISOString() : "" : () => input.value;
  }
  const text = h("label", { for: id }, T(f.l), !f.r && f.t !== "checkbox" && !f.any && h("i", {}, " " + T("optional")));
  const e = f.t === "checkbox" ? h("div", { class: "field tick wide" }, input, text, f.hint && h("small", {}, f.hint), err)
    : h("div", { class: "field" + (f.t === "textarea" || f.wide ? " wide" : "") }, text, input, f.hint && h("small", {}, f.hint), err);
  return { f, e, get, input, err };
}

/** A form. `send` gets the values; an error with a field is shown under that field. */
function form(fields, button, send, more) {
  const fs = fields.map(field), msg = h("p", { class: "err", role: "alert", hidden: true }), go = h("button", { class: "go" }, T(button));
  const values = () => Object.fromEntries(fs.map(x => [x.f.k, x.get()]));
  const look = () => { const v = values(); for (const x of fs) if (x.f.show) x.e.hidden = !x.f.show(v); };
  const fail = (x, text) => { x.err.textContent = text; x.err.hidden = false; x.input.setAttribute("aria-invalid", "true"); };
  const e = h("form", { class: "form", novalidate: true, oninput: look, onchange: look, onsubmit: async ev => {
    ev.preventDefault();
    msg.hidden = true;
    for (const x of fs) { x.err.hidden = true; x.input.removeAttribute("aria-invalid"); }
    const v = values();
    const lack = fs.filter(x => x.f.r && !x.e.hidden && (v[x.f.k] === "" || (Array.isArray(v[x.f.k]) && !v[x.f.k].length)));
    if (lack.length) { lack.forEach(x => fail(x, T("Please fill this in."))); lack[0].input.focus(); return; }
    for (const x of fs) if (x.e.hidden) delete v[x.f.k];
    go.disabled = true;
    try { await send(v, ev.submitter); } catch (err) {
      const x = fs.find(y => y.f.k === err.field && !y.e.hidden);
      if (x) { fail(x, err.message); x.input.focus(); } else { fill(msg, err.message, err.code === "wallet" && [" ", h("a", { href: "#wallet" }, T("Wallet"))], err.code === "resume" && [" ", h("a", { href: "#resume" }, T("Resume"))]); msg.hidden = false; }
      if (err.status === 401) showError(err);
    }
    go.disabled = false;
  } }, fs.map(x => x.e), msg, h("div", { class: "row wide" }, go, more));
  look();
  return e;
}

/** A small window with a form in it. */
function ask(title, note, fields, button, send) {
  const close = () => { d.close(); d.remove(); };
  const d = h("dialog", { "aria-label": T(title), oncancel: () => setTimeout(close) }, h("h2", {}, T(title)), note && h("p", { class: "note" }, note),
    form(fields, button, async v => { await send(v); close(); }, h("button", { type: "button", class: "go plain", onclick: close }, T("Cancel"))));
  document.body.append(d);
  d.showModal();
}

/** A button that does one thing. With `sure`, it asks first. */
function act(text, path, data, { sure, done, then = () => route(), plain = true } = {}) {
  const run = async () => { await post(path, data); if (done) say(T(done)); then(); };
  const b = h("button", { type: "button", class: "small" + (plain ? " plain" : ""), onclick: async () => {
    if (sure) return ask(text, sure, [], text, run);
    b.disabled = true;
    try { await run(); } catch (err) { say(err.message); }
    b.disabled = false;
  } }, T(text));
  return b;
}
const popup = (text, fn, plain = true) => h("button", { type: "button", class: "small" + (plain ? " plain" : ""), onclick: fn }, T(text));
const link = (text, href, cls = "small plain") => h("a", { class: cls, href }, T(text));
const tabs = items => h("div", { class: "tabs" }, items.map(([p, t]) => h("a", { href: "#" + p, "aria-current": location.hash.slice(1).split("/")[0] === p ? "page" : undefined }, T(t))));
const item = (title, sub, side, ...more) => h("article", { class: "item" }, h("div", {}, h("h3", {}, title), sub && h("div", { class: "meta" }, flat([sub]).map(t => h("span", {}, t)))), side && h("div", { class: "side" }, side), more.length ? h("div", { class: "wide" }, more) : "");
const many = (rows, draw, none) => rows.length ? h("div", { class: "items" }, rows.map(draw)) : empty(T(none));
const options = (rows, k = "id") => rows.map(r => [r[k], r.name]);
const CURRENCY = [["INR", "₹ INR"], ["USD", "$ USD"], ["GBP", "£ GBP"]];
const today = (add = 0) => { const d = new Date(Date.now() + add * 864e5); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10); };
