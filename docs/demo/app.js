"use strict";
/* Menu, language and moving between pages. */

const NAV = [                                       // address, label, who sees it
  ["home", "Home", () => !me.id || (me.candidate && !me.staff)], ["jobs", "Jobs", () => can("job.search") && !me.staff], ["applications", "My applications", () => me.candidate], ["profile", "My profile", () => me.candidate],
  ["gigs", "Gigs", () => (!me.id || can("gig.apply")) && !me.staff],
  ["my-jobs", "Our jobs", () => me.org && can("job.edit_own_org") && !me.staff], ["find", "Find candidates", () => can("candidate.search") && !me.staff], ["consultants", "Consultants", () => me.org && can("sourcing.respond") && !me.staff], ["my-gigs", "Our gigs", () => me.org && can("gig.post") && !me.staff],
  ["sourcing", "My requests", () => can("sourcing.request") && !me.staff], ["team", "Team", () => me.org && can("org.manage_users") && !me.staff], ["students", "Students", () => can("campus.manage_drives") && !me.staff],
  ["wallet", "Wallet", () => can("job.post", "candidate.download_profile") && !me.staff],
  ["overview", "Data studio", () => me.staff], ["orgs", "Companies", () => can("org.verify")], ["users", "Users", () => me.staff], ["all-tickets", "Support tickets", () => can("support.manage")], ["audit", "Audit trail", () => can("audit.read")], ["master", "Fixed lists", () => can("admin.manage_master_data")], ["platform", "Platform", () => me.staff],
  ["numbers", "Numbers", () => me.id && numberPages().length], ["smart-tools", "Smart tools", () => !me.staff], ["support", "Help", () => !me.staff]];
/** The first page after signing in. */
const start = () => me.staff ? "overview" : me.org && can("job.edit_own_org") ? "my-jobs" : can("campus.manage_drives") ? "students" : can("sourcing.request") ? "sourcing" : me.gig && !me.candidate ? "gig-profile" : "home";

const ROUTE = { home, jobs, job, company, applications, profile, resume, tests, alerts, blocks, "my-jobs": myJobs, "post-job": postJob, applicants, board, find, candidate, consultants, sourcing, team, students, gigs, "gig-profile": gigProfile, "my-gigs": myGigs, wallet, notifications, support, account, login, register,
  orgs: (s, q) => orgs(s === "find" ? "pending" : s, q), users, audit, "all-tickets": allTickets, master, platform, overview, kpis: stakeholderKpis, sql: sqlWorkspace, tables: tableExplorer, schema: schema3d, simulator: hiringSimulator, performance: performancePage, "smart-tools": smartTools,
  numbers: (role, id) => { const l = numberPages(); if (!l.length) { showError(Object.assign(new Error("Please log in first."), { status: 401 })); return; } person(l.some(p => p[0] === role) ? role : l[0][0], id); } };
const PARENT = { job: "jobs", resume: "profile", tests: "profile", alerts: "profile", blocks: "profile", "post-job": "my-jobs", applicants: "my-jobs", board: "my-jobs", candidate: "find", "gig-profile": "gigs", kpis: "overview", sql: "overview", tables: "overview", schema: "overview", simulator: "overview", performance: "overview" };

function drawNav() {
  const here = location.hash.slice(1).split("/")[0] || start();
  fill(nav, NAV.filter(n => n[2]()).map(([k, t]) => h("a", { href: "#" + k, "aria-current": k === here || k === PARENT[here] ? "page" : undefined, onclick: e => { if (location.hash === "#" + k) { e.preventDefault(); route(); } } }, T(t))));
  const on = nav.querySelector("[aria-current]");
  if (on) nav.scrollLeft = on.offsetLeft - nav.offsetLeft - 60;
  fill($("who"), h("select", { "aria-label": "Language", onchange: e => setLanguage(e.target.value) }, lists.languages.map(l => h("option", { value: l.code, selected: l.code === me.lang }, { en: "English", hi: "हिन्दी", te: "తెలుగు" }[l.code] || l.name))),
    h("button", { type: "button", "aria-pressed": String(theme.dark), onclick: () => { theme.set(!theme.dark); drawNav(); } }, T(theme.dark ? "Light mode" : "Dark mode")),
    me.id ? [h("a", { href: "#notifications" }, T("Notifications"), me.unread > 0 && h("b", { class: "count" }, me.unread > 99 ? "99+" : me.unread)), h("a", { href: "#account" }, me.name),
      h("button", { type: "button", onclick: async () => { try { await post("logout"); } catch { /* the session had ended already */ } await refreshMe(); location.hash = "home"; route(); } }, T("Log out"))]
      : [h("a", { href: "#login" }, T("Log in")), h("a", { href: "#register" }, T("Register"))]);
  box.placeholder = T(me.staff ? "Search people and companies" : "Search companies");
  $("search-go").textContent = T("Search");
}

/** Reads who is signed in, then the labels in their language. */
async function refreshMe() {
  const old = me.lang;
  me = await api("me");
  if (!me.id) me.lang = localStorage.getItem("talentra-language") || "en";
  if (me.lang !== old) { words = (await api("words", { lang: me.lang })).words; document.documentElement.lang = me.lang; }
  drawNav();
}

async function setLanguage(code) {
  try {
    if (me.id) await post("language", { code });
    localStorage.setItem("talentra-language", code);
    await refreshMe(); route();
  } catch (err) { say(err.message); }
}

// ---------- search box ----------
let searchTurn = 0;
const closeSearch = () => { ++searchTurn; found.hidden = true; };
const pick = () => { box.value = ""; closeSearch(); };
$("search").addEventListener("submit", async e => {
  e.preventDefault();
  const q = box.value.trim(), mine = ++searchTurn;
  found.hidden = false;
  if (q.length < 2) { fill(found, h("p", {}, "Type at least 2 letters of a name.")); return; }
  fill(found, h("p", {}, "Searching…"));
  try {
    const d = await api("search", { q });
    if (mine !== searchTurn) return;
    fill(found, d.results.length ? d.results.map(r => h("a", { href: r.page === "company" ? "#company/" + r.id : `#numbers/${r.page}/${r.id}`, onclick: pick }, h("small", {}, r.kind), h("b", {}, r.name), h("span", {}, r.sub || "")))
      : h("p", {}, `Nothing found for “${q}”.`));
  } catch (err) { if (mine === searchTurn) fill(found, h("p", {}, err.message)); }
});
document.addEventListener("click", e => { if (!$("search").contains(e.target)) closeSearch(); });
document.addEventListener("keydown", e => { if (e.key === "Escape") closeSearch(); });
$("skip").addEventListener("click", e => { e.preventDefault(); main.focus(); });

// ---------- moving between pages ----------
function route() {
  const parts = location.hash.slice(1).split("/").map(p => { try { return decodeURIComponent(p); } catch { return ""; } });
  const name = ROUTE[parts[0]] ? parts[0] : start();
  for (const d of document.querySelectorAll("dialog")) d.remove();
  closeSearch(); drawNav();
  last = name === "numbers" ? last : null;
  document.title = `${T((NAV.find(n => n[0] === (PARENT[name] || name)) || ["", "Talentra"])[1])} | Talentra`;
  if (route.at !== location.hash) scrollTo(0, 0);
  route.at = location.hash;
  ROUTE[name](...parts.slice(1).map(p => p || undefined));
}
addEventListener("hashchange", route);

// ---------- averages are worked out in the background the first time ----------
let had = -1;
async function watch() {
  let s;
  try { s = await api("status"); } catch { setTimeout(watch, 15000); return; }
  const a = s.averages, n = a.ready.length;
  $("foot").textContent = `MySQL database “${s.database}”, filled with sample data. The people and companies are made up.` + (a.running ? ` Averages are being worked out: ${n} of ${a.total} ready.` : "");
  if (n !== had) { if (had >= 0 && waiting) waiting(); had = n; }
  setTimeout(watch, a.running ? 3000 : 60000);
}

(async () => {
  try { lists = await api("lists"); await refreshMe(); } catch (err) { showError(err); return; }
  route(); watch();
})();
