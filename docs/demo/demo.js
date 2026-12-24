"use strict";
/* The online demo. There is no server: a worker runs the real Python code of the website on a copy of the sample database,
   inside this browser. The first pages come from saved answers, so that nobody has to wait for the worker.
   Changes are kept in this browser tab and can be thrown away with "Start again". */
(() => {
  const ROLES = [["admin", "Super Admin", "super_admin.1@talentra.example.test"], ["staff", "Admin", "admin.3@talentra.example.test"], ["employer", "Employer", "employer.1@org.example.test"], ["recruiter", "Recruiter", "recruiter.2@org.example.test"],
    ["candidate", "Candidate", "lakshmi.nair.963@example.test"], ["gig", "Gig worker", "gig_worker.1@gig.example.test"], ["consultant", "Consultant", "consultant.4@consult.example.test"], ["officer", "Placement Officer", "placement_officer.1@campus.example.test"], ["guest", "Guest", null]];
  const SAVED = ["admin", "employer", "candidate", "guest"], KEY = "talentra-demo-2", find = k => ROLES.find(r => r[0] === k);
  let s = { role: "admin", log: [] };                      // log: every change so far, done again after a reload
  try { const x = JSON.parse(sessionStorage.getItem(KEY)); if (x && find(x.role) && Array.isArray(x.log)) s = x; } catch { /* storage is off */ }
  const keep = () => { try { sessionStorage.setItem(KEY, JSON.stringify(s)); } catch { /* storage is off or full */ } };
  const enter = role => { if (s.log.length) s.log.push({ method: "POST", name: "__as", q: { email: find(role)[2] } }); s.role = role; keep(); };
  const asked = new URLSearchParams(location.search).get("as");
  if (find(asked)) { if (asked !== s.role) enter(asked); history.replaceState(null, "", location.pathname + location.hash); }

  const real = window.fetch.bind(window), saved = SAVED.includes(s.role) && !s.log.length ? real("data/" + s.role + ".json").then(r => r.json()).catch(() => null) : null;
  const reply = (status, body) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

  // ---------- the worker
  let worker = null, ready = null, n = 0, note = () => { };
  const open = new Map();
  const ask = m => new Promise((yes, no) => { open.set(++n, [yes, no]); worker.postMessage({ id: n, ...m }); });
  function begin() {
    if (ready) return ready;
    worker = new Worker("engine/worker.js", { type: "module" });
    const fail = text => { for (const [, no] of open.values()) no(new Error(text)); open.clear(); };
    worker.onmessage = e => { const p = open.get(e.data.id); open.delete(e.data.id); if (p) e.data.error ? p[0](Promise.reject(new Error(e.data.error))) : p[0](e.data.out); };
    worker.onerror = () => fail("The demo database could not start.");
    note("Starting the database…");
    ready = ask({ start: { email: find(s.role0 || s.role)[2], agent: navigator.userAgent, log: s.log } }).then(() => note(""), err => { note("The database could not start. Reload the page to try again."); ready = null; worker.terminate(); throw err; });
    return ready;
  }
  const hash = async text => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode("talentra" + text)))].map(b => b.toString(16).padStart(2, "0")).join("");

  window.fetch = async (url, options) => {
    if (!String(url).startsWith("/api/")) return real(url, options);
    const [name, query = ""] = String(url).slice(5).split("?"), method = options?.method === "POST" ? "POST" : "GET";
    if (method === "GET" && saved && !s.log.length) {
      const d = await saved, q = [...new URLSearchParams(query)].sort(), key = name + (q.length ? "?" + new URLSearchParams(q) : "");
      if (d && key in d.get) return reply(200, d.get[key]);
    }
    const q = method === "POST" ? JSON.parse(options.body || "{}") : Object.fromEntries(new URLSearchParams(query));
    for (const k of ["password", "password2", "old", "new", "current", "again"]) if (method === "POST" && typeof q[k] === "string" && q[k].length >= 10) q[k] = await hash(q[k]);     // a typed password is never kept
    try { await begin(); } catch { return reply(503, { error: "The demo database could not start in this browser. Reload the page, or use a current version of Chrome, Edge, Firefox or Safari." }); }
    const m = { method, name, q, clock: new Date().toISOString().slice(0, 19) }, [status, body] = await ask({ call: m });
    if (method === "POST" && status === 200 && !["sql-run", "scam"].includes(name)) {
      if (!s.log.length) s.role0 = s.role;
      s.log.push(m); keep();
    }
    if (name === "me" && status === 200) shown(body);
    return reply(status, body);
  };

  // ---------- the bar on top
  let pick = null;
  function shown(me) {                                      // the menu follows logins and logouts inside the page
    if (!pick || !s.log.length) return;
    pick.querySelector("[data-other]")?.remove();
    const now = me.id === null ? "guest" : s.log.findLast(x => ["__as", "login", "register", "logout"].includes(x.name)), role = typeof now === "string" ? now : !now ? s.role0 : ROLES.find(r => r[2] && r[2] === String(now.q.email).toLowerCase())?.[0];
    if (role) { pick.value = role; s.role = role; keep(); } else { const o = new Option(me.name, "", false, true); o.dataset.other = "1"; pick.append(o); }
  }
  addEventListener("DOMContentLoaded", () => {
    const make = (tag, text) => Object.assign(document.createElement(tag), { textContent: text || "" });
    const bar = make("div"), back = Object.assign(make("a", "About the project"), { href: "../" }), again = Object.assign(make("button", "Start again"), { type: "button", title: "Throw away your changes" }), state = make("span");
    pick = make("select"); pick.setAttribute("aria-label", "See the demo as"); state.className = "state"; state.setAttribute("role", "status");
    for (const [k, t] of ROLES) pick.append(new Option(t, k, k === s.role, k === s.role));
    pick.onchange = () => { enter(pick.value); location.hash = ""; location.reload(); };
    again.onclick = () => { s = { role: s.role, log: [] }; keep(); location.hash = ""; location.reload(); };
    note = t => { state.textContent = t; state.hidden = !t; }; note("");
    bar.className = "demobar"; bar.append(make("span", "Demo with made-up data. Your changes stay in this tab. You see it as"), pick, again, back, state); document.body.prepend(bar);
    if (!navigator.connection?.saveData) setTimeout(() => begin().catch(() => { }), 1200);
  });
})();
