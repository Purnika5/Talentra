"use strict";
/* Data studio, for admins: overview, stakeholder KPIs, SQL workspace, table explorer, 3D schema, hiring simulator and performance. */

const STUDIO = [["overview", "Overview", "The whole database in a few numbers"], ["kpis", "Stakeholder KPIs", "What matters to candidates, companies, consultants, gig workers, colleges, finance and the platform team"],
  ["sql", "SQL workspace", "Ask the database your own questions. It can only read"], ["tables", "Table explorer", "Columns, links and sample rows of every table"],
  ["schema", "3D schema", "All tables and foreign keys as a model you can turn"], ["simulator", "Hiring simulator", "How many applicants a job needs, from real results"], ["performance", "Performance", "How fast the most important queries answer"]];
const studioTabs = () => { const here = location.hash.slice(1).split("/")[0] || "overview"; return h("div", { class: "tabs" }, STUDIO.map(([k, t]) => h("a", { href: "#" + k, "aria-current": k === here ? "page" : undefined }, t))); };
const kpiValue = (v, unit) => v === null || v === undefined ? "–" : unit === "INR" ? money(v) : unit === "%" ? num(v) + "%" : num(v, unit === "of 5" ? 2 : 1) + (unit ? " " + unit : "");
const rowsOf = t => (t.exact ? "" : "about ") + num(t.rows);
const size = b => b >= 1e9 ? num(b / 1e9) + " GB" : b >= 1e6 ? num(b / 1e6) + " MB" : num(b / 1e3) + " KB";
let sqlDraft = "SELECT job_status, COUNT(*) AS jobs\nFROM job_requirement\nGROUP BY job_status\nORDER BY jobs DESC";
const openSql = sql => { sqlDraft = sql; location.hash = "sql"; };

// ---------- overview ----------
const overview = () => show("Overview", "The Talentra database at a glance.", async () => ({ map: await api("schema-map"), k: await api("kpis") }), ({ map, k }) => {
  if (!k.ready) waiting = overview;
  const all = map.tables, exact = all.every(t => t.exact), sum = f => all.reduce((n, t) => n + f(t), 0);
  const byModule = map.modules.map(m => [m, all.filter(t => t.module === m).reduce((n, t) => n + t.rows, 0)]).sort((a, b) => b[1] - a[1]);
  const wanted = ["Time to hire", "Offers accepted", "Jobs filled", "Gigs that found a worker"];
  fill(main, studioTabs(),
    h("section", { class: "big" }, [[num(all.length), "tables"], [num(map.links.length), "foreign keys"], [(exact ? "" : "~") + num(sum(t => t.rows)), "rows"], [size(sum(t => t.bytes)), "on disk"]].map(([v, t]) => h("div", {}, h("b", {}, v), h("span", {}, t)))),
    section("Key results", k.ready ? "" : kpiWait(k), h("div", { class: "kpis" }, k.rows.filter(r => wanted.includes(r.name)).map(r => kpiCard(r))), h("div", { class: "row" }, link("All KPIs", "#kpis"))),
    section("Explore", "", h("div", { class: "cats three" }, STUDIO.slice(1).map(([p, t, about]) => h("a", { href: "#" + p }, h("b", {}, t), h("span", {}, about))))),
    section("Rows in each module", exact ? "" : "Large tables use MySQL's own estimate.", barList(byModule, { format: v => num(v) })));
});

// ---------- KPIs ----------
const kpiWait = k => k.state.errors.kpis || "The KPIs are being worked out from the whole database. This page fills in by itself.";
const kpiCard = r => h("article", { class: "kpi" }, h("h3", {}, r.name), h("b", {}, kpiValue(r.value, r.unit)), h("p", {}, r.about), h("button", { type: "button", class: "small plain", "aria-label": "Show the SQL of " + r.name, onclick: () => openSql(r.sql) }, "Show the SQL"));

const monthName = k => `${MONTHS[k.slice(4) - 1].slice(0, 3)} ${k.slice(0, 4)}`;
/** One trend: the last full month in words, twelve columns, and the same numbers as a table. The current month is grey, because it is not over. */
function trendCard(t) {
  const value = v => v === null ? T("no data") : kpiValue(v, t.unit), top = Math.max(...t.points.map(p => p[1] || 0)) || 1, [last, before] = [t.points.at(-2), t.points.at(-3)];
  const change = last[1] !== null && before[1] ? Math.round((last[1] / before[1] - 1) * 100) : null;
  const rest = `${monthName(t.points.at(-1)[0])}, so far: ${value(t.points.at(-1)[1])}`, tip = h("p", { class: "tip", "aria-live": "polite" }, rest), say = p => () => { tip.textContent = `${monthName(p[0])}: ${value(p[1])}`; };
  return h("article", { class: "trend" }, h("h3", {}, t.name), h("div", { class: "now" }, h("b", {}, value(last[1])), h("span", {}, `${T("in")} ${monthName(last[0])}`, change !== null && `, ${change > 0 ? "up" : change < 0 ? "down" : "no change"}${change ? ` ${num(Math.abs(change))}%` : ""} from ${monthName(before[0])}`)), h("p", {}, t.about),
    h("div", { class: "plot", onmouseleave: () => { tip.textContent = rest; } }, t.points.map((p, i) => h("button", { type: "button", class: i === t.points.length - 1 ? "part" : undefined, "aria-label": `${monthName(p[0])}: ${value(p[1])}`, onmouseenter: say(p), onfocus: say(p), onclick: say(p) }, p[1] > 0 && h("i", { style: `height:${Math.max(p[1] / top * 100, 1.5).toFixed(1)}%` })))),
    h("div", { class: "ends", "aria-hidden": "true" }, h("span", {}, monthName(t.points[0][0])), h("span", {}, monthName(t.points.at(-1)[0]))), tip,
    h("details", {}, h("summary", {}, "Show as a table"), h("table", {}, h("tbody", {}, t.points.map(p => h("tr", {}, h("td", {}, monthName(p[0])), h("td", { class: "num" }, value(p[1]))))))),
    h("div", { class: "row" }, h("button", { type: "button", class: "small plain", "aria-label": "Show the SQL of " + t.name, onclick: () => openSql(t.sql) }, "Show the SQL")));
}

const stakeholderKpis = (pick = "") => show("Stakeholder KPIs", "Each number comes straight from the database, with its meaning and its SQL.", () => api("kpis"), k => {
  if (!k.ready) waiting = () => stakeholderKpis(pick);
  const groups = [...new Set(k.rows.map(r => r.group))], slug = g => g.toLowerCase().replaceAll(" ", "-"), on = groups.find(g => slug(g) === pick);
  fill(main, studioTabs(),
    h("div", { class: "tabs sub" }, [["", "Everyone"], ...groups.map(g => [slug(g), g])].map(([s, t]) => h("a", { href: "#kpis" + (s && "/" + s), "aria-current": s === (on ? pick : "") ? "page" : undefined }, t))),
    !k.ready && h("p", { class: "note" }, kpiWait(k)),
    !on && k.trends.length > 0 && section("The last 12 months", "Point at a column to see its month. The grey column is the current month, which is not over yet.", h("div", { class: "trends" }, k.trends.map(trendCard))),
    groups.filter(g => !on || g === on).map(g => section(g, "", h("div", { class: "kpis" }, k.rows.filter(r => r.group === g).map(kpiCard)))),
    (!on || on === "Employers and recruiters") && k.ready && section("Where good applications come from", "Results by the way the candidate applied.",
      tableOf(["Source", "Applications", "Shortlisted or further", "Joined", "Joined, share"], k.sources.map(s => [label(s.source), s.applications, s.shortlisted_or_further, s.joined, num(s.joined / s.applications * 100) + "%"])),
      h("button", { type: "button", class: "small plain", onclick: () => openSql(k.source_sql) }, "Show the SQL")),
    k.at && h("p", { class: "note" }, `Worked out on ${time(new Date(k.at * 1000).toISOString().slice(0, 19).replace("T", " "))}. They are worked out again when the data has clearly grown.`));
});

// ---------- SQL workspace ----------
const EXAMPLES = [["Applications by status", "SELECT application_status, COUNT(*) AS applications\nFROM job_application\nGROUP BY application_status\nORDER BY applications DESC"],
  ["Most wanted skills", "SELECT s.skill_name, COUNT(*) AS open_jobs\nFROM job_skill k\nJOIN skill s ON s.id = k.skill_id\nJOIN job_requirement j ON j.id = k.job_requirement_id\nWHERE j.job_status = 'open'\nGROUP BY s.skill_name\nORDER BY open_jobs DESC\nLIMIT 10"],
  ["Hires each month", "SELECT DATE_FORMAT(changed_at, '%Y-%m') AS month, COUNT(*) AS joined\nFROM application_status_history\nWHERE new_status = 'joined'\nGROUP BY month\nORDER BY month DESC\nLIMIT 12"],
  ["Companies with most open jobs", "SELECT o.organisation_name, COUNT(*) AS open_jobs\nFROM job_requirement j\nJOIN organisation o ON o.id = j.organisation_id\nWHERE j.job_status = 'open'\nGROUP BY o.id, o.organisation_name\nORDER BY open_jobs DESC\nLIMIT 10"]];

/** A result as it came from MySQL: exact values, NULL written out, no rounding. */
const rawTable = (heads, rows) => h("div", { class: "scroll grid", tabindex: "0", role: "region", "aria-label": "Rows" }, h("table", {}, h("thead", {}, h("tr", {}, heads.map((c, i) => h("th", { class: rows.some(r => typeof r[i] === "number") && "num" }, c)))),
  h("tbody", {}, rows.map(r => h("tr", {}, r.map(v => h("td", { class: v === null ? "null" : typeof v === "number" ? "num" : undefined }, v === null ? "NULL" : v === "" ? "''" : String(v))))))));

function saveCsv(heads, rows) {
  const one = v => { let s = v === null ? "" : String(v); if (typeof v === "string" && /^[=+\-@\t\r]/.test(s)) s = "'" + s; return /[",\n\r]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s; };      // the ' stops a spreadsheet from running a text as a formula
  const url = URL.createObjectURL(new Blob(["\ufeff" + [heads, ...rows].map(r => r.map(one).join(",")).join("\r\n")], { type: "text/csv" }));
  h("a", { href: url, download: "talentra-query.csv" }).click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

function sqlWorkspace() {
  ++turn; waiting = null;
  setHero("SQL workspace", "Read-only. A query may run for 10 seconds and shows up to 500 rows. Each one is written to the audit trail.");
  const out = h("div", { class: "out", "aria-live": "polite" }), area = h("textarea", { id: "sql", class: "code", rows: 9, spellcheck: "false", autocapitalize: "off", maxlength: 20000, oninput: () => { sqlDraft = area.value; } });
  area.value = sqlDraft;
  const go = h("button", { type: "button", class: "go", onclick: run }, "Run query");
  async function run() {
    go.disabled = true; fill(out, empty("Running…"));
    try {
      const d = await post("sql-run", { sql: area.value });
      fill(out, h("p", { class: "sum" }, `${plural(d.rows.length, "row")}${d.more ? " shown, there are more" : ""} in ${num(d.ms)} ms`), d.rows.length ? [rawTable(d.heads, d.rows), h("div", { class: "row" }, h("button", { type: "button", class: "small plain", onclick: () => saveCsv(d.heads, d.rows) }, "Save as CSV"))] : empty("The query worked, and no rows match."));
    } catch (err) { if (err.status === 401) showError(err); else fill(out, h("div", { class: "err", role: "alert" }, err.message)); }
    go.disabled = false;
  }
  area.addEventListener("keydown", e => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); if (!go.disabled) run(); } });
  fill(main, studioTabs(), h("label", { for: "sql", class: "lab" }, "Your query"), area, h("div", { class: "row" }, go, link("Table explorer", "#tables", "go plain mid")),
    h("div", { class: "try chips" }, "Try: ", EXAMPLES.map(([t, s]) => chipButton(t, () => { area.value = sqlDraft = s; run(); }))), h("p", { class: "note" }, "Ctrl and Enter also run the query. Passwords, sessions, devices, contact details and identity numbers cannot be read here."), out);
}

// ---------- table explorer ----------
const tableExplorer = name => name ? oneTable(name) : show("Table explorer", "Choose a table to see its columns, links and sample rows.", () => api("schema-map"), d => {
  const list = h("div", {}), input = h("input", { type: "search", class: "in", placeholder: "Find a table, such as job", "aria-label": "Find a table", oninput: draw });
  function draw() {
    const q = input.value.trim().toLowerCase().replaceAll(" ", "_");
    const hit = d.tables.filter(t => t.name.includes(q));
    fill(list, hit.length ? d.modules.map(m => [m, hit.filter(t => t.module === m)]).filter(x => x[1].length).map(([m, ts]) => section(m, "", h("div", { class: "tiles" }, ts.map(t => h("a", { href: "#tables/" + t.name }, h("b", {}, t.name), h("span", {}, `${rowsOf(t)} rows, ${t.columns} columns`)))))) : empty("No table has that name."));
  }
  fill(main, studioTabs(), h("div", { class: "finder" }, input), list); draw();
});

const oneTable = name => show(name, "", () => api("table-view", { name }), t => {
  setHero(t.name, `${t.module}. ${rowsOf(t)} rows, ${size(t.bytes)}.`);
  const to = Object.fromEntries(t.out.map(x => [x.column, x])), KEY = { PRI: "Primary key", UNI: "Unique", MUL: "Index" };
  fill(main, studioTabs(), h("div", { class: "row" }, link("All tables", "#tables"), link("Show in 3D", "#schema/" + t.name), !t.private && h("button", { type: "button", class: "small plain", onclick: () => openSql(`SELECT *\nFROM ${t.name}\nLIMIT 100`) }, "Query this table")),
    section("Columns", "", h("div", { class: "scroll" }, h("table", { class: "t" }, h("thead", {}, h("tr", {}, ["Column", "Type", "Can be empty", "Key", "Points to"].map(c => h("th", {}, c)))),
      h("tbody", {}, t.columns.map(c => h("tr", {}, [c.name, c.type, c.null ? "Yes" : "No", KEY[c.key] || "–", to[c.name] ? h("a", { href: "#tables/" + to[c.name].to }, `${to[c.name].to}.${to[c.name].ref}`) : "–"].map((v, i) => h("td", { "data-l": ["Column", "Type", "Can be empty", "Key", "Points to"][i] }, v)))))))),
    section("Tables that point here", "", t.in.length ? h("ul", { class: "chips" }, t.in.map(x => h("li", {}, h("a", { class: "chip", href: "#tables/" + x.from }, `${x.from}.${x.column}`)))) : empty("None.")),
    section("Sample rows", "", t.private ? empty("This table holds private data, so its rows are not shown.") : t.sample.length ? rawTable(t.heads, t.sample) : empty("This table is empty.")));
});

// ---------- 3D schema ----------
const HUES = ["#dff57a", "#7cc7ff", "#ff9d8a", "#5fe0b0", "#ffc65c", "#c7a6ff", "#ff8fc8", "#8fe3f0", "#e8b48a", "#a9d86e", "#b9c6ff", "#f2f2f2", "#cccccc"];
const schema3d = first => show("3D schema", "Drag to turn, scroll to zoom, and choose a dot to see its table. Bigger dots hold more rows.", () => api("schema-map"), d => {
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches, golden = Math.PI * (3 - Math.sqrt(5));
  const ball = (i, n) => { const y = n < 2 ? 0 : 1 - 2 * (i + .5) / n, r = Math.sqrt(1 - y * y); return [r * Math.cos(golden * i), y, r * Math.sin(golden * i)]; };
  const most = Math.log10(Math.max(...d.tables.map(t => t.rows)) + 10), nodes = [], at = {};
  d.modules.forEach((m, k) => {
    const c = ball(k, d.modules.length), ts = d.tables.filter(t => t.module === m);
    ts.forEach((t, i) => { const p = ball(i, ts.length), w = .17 + .02 * ts.length; at[t.name] = nodes.length; nodes.push({ t, m, hue: HUES[k % HUES.length], p: c.map((v, j) => v + p[j] * w), r: 3 + 8 * (Math.log10(t.rows + 1) / most) ** 2 }); });
  });
  const lines = d.links.map(l => [at[l.from], at[l.to]]).filter(([a, b]) => a !== undefined && b !== undefined && a !== b);
  const canvas = h("canvas", { class: "space", tabindex: "0", role: "img", "aria-label": `Model of ${d.tables.length} tables and ${d.links.length} foreign keys. Arrow keys turn it, plus and minus zoom. The same tables are listed below.` });
  const info = h("div", {}), tip = h("div", { class: "nodetip", hidden: true }), legend = h("div", { class: "legend" });
  let yaw = .5, tilt = -.3, zoom = 1, chosen = null, module = null, over = null, drag = null, spin = !still, dirty = true, seen = [];
  const near = i => new Set(lines.flatMap(([a, b]) => a === i ? [b] : b === i ? [a] : []));

  function details() {
    [...legend.children].forEach((b, i) => b.setAttribute("aria-pressed", module === d.modules[i]));
    if (chosen !== null) {
      const t = nodes[chosen].t, out = d.links.filter(l => l.from === t.name), back = d.links.filter(l => l.to === t.name);
      const chips = (ls, k) => ls.length ? h("div", { class: "chips" }, [...new Set(ls.map(l => l[k]))].map(n => chipButton(n, () => choose(at[n])))) : empty("None.");
      fill(info, section(t.name, `${t.module}. ${rowsOf(t)} rows, ${t.columns} columns.`, h("div", { class: "pair" }, h("div", {}, h("h3", {}, "Points to"), chips(out, "to")), h("div", {}, h("h3", {}, "Used by"), chips(back, "from"))), h("div", { class: "row" }, link("Open the table", "#tables/" + t.name))));
    } else {
      const ts = nodes.map((n, i) => [n, i]).filter(([n]) => !module || n.m === module);
      fill(info, section(module || "All tables", plural(ts.length, "table"), h("div", { class: "chips" }, ts.map(([n, i]) => chipButton(n.t.name, () => choose(i))))));
    }
    dirty = true;
  }
  function choose(i) { chosen = chosen === i ? null : i; module = null; spin = false; details(); }
  fill(legend, d.modules.map((m, k) => h("button", { type: "button", "aria-pressed": "false", onclick: () => { module = module === m ? null : m; chosen = null; details(); } }, h("i", { style: "background:" + HUES[k % HUES.length] }), m)));

  function draw() {
    const w = canvas.clientWidth, hh = canvas.clientHeight, dpr = Math.min(devicePixelRatio || 1, 2);
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(hh * dpr)) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(hh * dpr); }
    const g = canvas.getContext("2d"), s = Math.min(w, hh) * .34 * zoom, cy = Math.cos(yaw), sy = Math.sin(yaw), ct = Math.cos(tilt), st = Math.sin(tilt);
    const spot = ([x, y, z]) => { const a = x * cy + z * sy, b = z * cy - x * sy, c = y * ct - b * st, e = y * st + b * ct, f = 3.4 / (3.4 + e); return { x: w / 2 + a * s * f, y: hh / 2 + c * s * f, z: e, f }; };
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, hh);
    seen = nodes.map(n => spot(n.p));
    const friends = chosen === null ? null : near(chosen), lit = i => chosen !== null ? i === chosen || friends.has(i) : !module || nodes[i].m === module;
    for (const strong of [false, true]) {
      g.beginPath();
      for (const [a, b] of lines) { const on = chosen !== null ? a === chosen || b === chosen : module ? nodes[a].m === module || nodes[b].m === module : false; if (on === strong) { g.moveTo(seen[a].x, seen[a].y); g.lineTo(seen[b].x, seen[b].y); } }
      g.strokeStyle = strong ? "rgba(223,245,122,.6)" : chosen !== null || module ? "rgba(191,216,208,.07)" : "rgba(191,216,208,.2)"; g.lineWidth = strong ? 1.4 : 1; g.stroke();
    }
    for (const i of nodes.map((_, k) => k).sort((a, b) => seen[b].z - seen[a].z)) {
      const n = nodes[i], q = seen[i];
      g.globalAlpha = lit(i) ? Math.max(.45, Math.min(1, .8 - q.z * .35)) : .14;
      g.fillStyle = n.hue; g.beginPath(); g.arc(q.x, q.y, n.r * q.f * Math.sqrt(zoom), 0, 7); g.fill();
      if (i === chosen || i === over) { g.globalAlpha = 1; g.strokeStyle = "#fff"; g.lineWidth = 2; g.stroke(); }
    }
    g.globalAlpha = 1; g.textAlign = "center"; g.lineJoin = "round"; g.lineWidth = 4; g.strokeStyle = "#00251f";
    const write = (t, x, y, c, font) => { g.font = font; const half = g.measureText(t).width / 2 + 6; x = Math.max(half, Math.min(w - half, x)); g.strokeText(t, x, y); g.fillStyle = c; g.fillText(t, x, y); };
    if (chosen !== null) for (const i of [...friends, chosen]) write(nodes[i].t.name, seen[i].x, seen[i].y - 14, i === chosen ? "#dff57a" : "#fff", (i === chosen ? "700 15px " : "500 13px ") + getComputedStyle(document.body).fontFamily);
    else d.modules.forEach((m, k) => {
      if (module && m !== module) return;
      const q = spot(ball(k, d.modules.length).map(v => v * 1.42));
      if (!module && q.z > .35) return;                                    // names at the back would only cover the ones in front
      write(m, q.x, q.y, HUES[k % HUES.length], "650 14px " + getComputedStyle(document.body).fontFamily);
    });
  }
  const hit = e => { const b = canvas.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top; let best = null, far = 14; seen.forEach((q, i) => { const r = Math.hypot(q.x - x, q.y - y) - nodes[i].r; if (r < far) { far = r; best = i; } }); return [best, x, y]; };
  canvas.addEventListener("pointerdown", e => { canvas.setPointerCapture(e.pointerId); drag = { x: e.clientX, y: e.clientY, far: 0 }; spin = false; });
  canvas.addEventListener("pointermove", e => {
    if (drag) { const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.far += Math.abs(dx) + Math.abs(dy); drag.x = e.clientX; drag.y = e.clientY; yaw -= dx * .007; tilt = Math.max(-1.5, Math.min(1.5, tilt + dy * .007)); tip.hidden = true; dirty = true; return; }
    const [i, x, y] = hit(e);
    if (i !== over) { over = i; dirty = true; canvas.style.cursor = i === null ? "grab" : "pointer"; }
    tip.hidden = i === null;
    if (i !== null) { fill(tip, h("b", {}, nodes[i].t.name), `${rowsOf(nodes[i].t)} rows`); tip.style.left = Math.max(4, Math.min(x + 14, canvas.clientWidth - tip.offsetWidth - 4)) + "px"; tip.style.top = Math.max(4, y - 50) + "px"; }
  });
  canvas.addEventListener("pointerup", e => { const click = drag && drag.far < 6; drag = null; if (click) { const [i] = hit(e); if (i !== null) choose(i); else { chosen = module = null; details(); } } });
  canvas.addEventListener("pointercancel", () => { drag = null; });
  canvas.addEventListener("pointerleave", () => { over = null; tip.hidden = true; dirty = true; });
  const scale = f => { zoom = Math.max(.6, Math.min(4, zoom * f)); dirty = true; };
  canvas.addEventListener("wheel", e => { e.preventDefault(); scale(Math.exp(-e.deltaY * .0012)); }, { passive: false });
  canvas.addEventListener("keydown", e => {
    const move = { ArrowLeft: () => { yaw += .12; }, ArrowRight: () => { yaw -= .12; }, ArrowUp: () => { tilt = Math.max(-1.5, tilt - .12); }, ArrowDown: () => { tilt = Math.min(1.5, tilt + .12); }, "+": () => scale(1.15), "=": () => scale(1.15), "-": () => scale(1 / 1.15) }[e.key];
    if (move) { e.preventDefault(); spin = false; move(); dirty = true; }
  });
  const button = (t, fn) => h("button", { type: "button", class: "small plain", onclick: fn }, t);
  fill(main, studioTabs(), h("div", { class: "stage" }, h("div", { class: "view" }, canvas, tip), legend),
    h("div", { class: "row" }, button("Zoom in", () => scale(1.25)), button("Zoom out", () => scale(.8)), button("Turn or stop", () => { spin = !spin; }), button("Start again", () => { yaw = .5; tilt = -.3; zoom = 1; chosen = module = null; details(); })), info);
  if (at[first] !== undefined) choose(at[first]); else details();
  new ResizeObserver(() => { dirty = true; }).observe(canvas);
  (function tick() {
    if (!canvas.isConnected) return;                                       // the person opened another page
    if (spin && !drag && over === null) { yaw += .0016; dirty = true; }
    if (dirty) { dirty = false; draw(); }
    requestAnimationFrame(tick);
  })();
});

// ---------- hiring simulator ----------
/** The chance of at least `need` successes in n tries with chance p each. */
function chanceOf(need, n, p) {
  if (need <= 0) return 1;
  if (n < need || p <= 0) return 0;
  if (p >= 1) return 1;
  let log = n * Math.log1p(-p), below = Math.exp(log);
  for (let k = 1; k < need; k++) { log += Math.log((n - k + 1) / k) + Math.log(p) - Math.log1p(-p); below += Math.exp(log); }
  return Math.max(0, Math.min(1, 1 - below));
}
const STEP_NAMES = ["Applied", "Screening", "Shortlisted", "Interview", "Offered", "Joined"];

const hiringSimulator = (role = "") => show("Hiring simulator", "Plan a job before you post it. It starts from what really happened on Talentra, and you can change every step.", () => api("simulator", role ? { role } : {}), d => {
  const counts = d.steps.map(s => s.n), days = d.steps.at(-1).days, usual = d.jobs ? Math.max(1, Math.round(counts[0] / d.jobs)) : 50;
  const real = counts.slice(1).map((n, i) => counts[i] ? Math.min(100, n / counts[i] * 100) : 0), result = h("div", { "aria-live": "polite" });
  const number = (text, v, top) => { const input = h("input", { type: "number", min: 1, max: top, value: v, oninput: work }); return [input, h("label", { class: "field" }, h("b", {}, text), input)]; };
  const [open, openBox] = number("Openings", Math.max(1, Math.round(d.openings || 1)), 1000), [people, peopleBox] = number("Applicants you expect", usual, 100000);
  const slides = real.map((v, i) => { const show = h("output", {}), input = h("input", { type: "range", min: 0, max: 100, step: 1, value: Math.round(v), "aria-label": `${STEP_NAMES[i]} to ${STEP_NAMES[i + 1]}, percent`, oninput: work }); return { input, show, touched: false, e: h("label", { class: "slide" }, h("span", {}, `${STEP_NAMES[i]} → ${STEP_NAMES[i + 1]}`), input, show) }; });
  slides.forEach(s => s.input.addEventListener("input", () => { s.touched = true; work(); }));
  function work() {
    const read = (e, top) => Math.max(1, Math.min(top, Math.floor(Number(e.value)) || 1)), need = read(open, 1000), n = read(people, 100000);
    const rate = slides.map((s, i) => { const v = s.touched ? Number(s.input.value) : real[i]; s.show.textContent = num(v) + "%"; return v / 100; });
    const flow = [n]; rate.forEach(r => flow.push(flow.at(-1) * r));
    const p = rate.reduce((a, b) => a * b, 1), chance = chanceOf(need, n, p), level = chance >= .8 ? "good" : chance >= .5 ? "careful" : "bad";
    let safe = null;                                                       // smallest number of applicants with an 80% chance
    if (p > 0) { let lo = need, hi = Math.max(need, Math.ceil(need / p)); while (chanceOf(need, hi, p) < .8 && hi < 1e7) hi *= 2; while (lo < hi) { const m = Math.floor((lo + hi) / 2); chanceOf(need, m, p) >= .8 ? hi = m : lo = m + 1; } safe = lo; }
    fill(result, h("div", { class: "box " + level }, h("h3", {}, `${num(chance * 100, 0)}% chance to fill ${need === 1 ? "the opening" : `all ${num(need)} openings`}`),
      h("p", {}, safe === null ? "With a step at 0%, nobody can be hired." : `For an 80% chance you need about ${plural(safe, "applicant")}.` + (days ? ` People who were hired joined ${num(days, 0)} days after applying, on average.` : ""))),
      section("What to expect", "People at each step, from the applicants you expect.", barList(flow.map((v, i) => [STEP_NAMES[i], v]), { share: n, format: v => num(v) })));
  }
  const pick = h("select", { class: "in", id: "role", onchange: e => { location.hash = "simulator" + (e.target.value && "/" + e.target.value); } }, h("option", { value: "" }, "All jobs"), lists.roles.map(r => h("option", { value: r.id, selected: String(r.id) === String(role) }, r.name)));
  fill(main, studioTabs(), h("div", { class: "pair sim" }, h("div", {}, h("div", { class: "simtop" }, h("label", { class: "field", for: "role" }, h("b", {}, "Kind of job"), pick), openBox, peopleBox),
    h("p", { class: "note" }, d.few ? "Too few people were hired for this job, so the start values come from all jobs." : `Start values from ${plural(counts[0], "application")} for ${plural(d.jobs, "job")}.`),
    h("h3", {}, "People who go on to the next step"), slides.map(s => s.e), h("div", { class: "row" }, h("button", { type: "button", class: "small plain", onclick: () => { slides.forEach((s, i) => { s.touched = false; s.input.value = Math.round(real[i]); }); open.value = Math.max(1, Math.round(d.openings || 1)); people.value = usual; work(); } }, "Back to the real values"))), result));
  work();
});

// ---------- performance ----------
const performancePage = () => show("Performance", "The queries behind the busiest pages, timed on this computer with different example values.", () => api("performance"), d => {
  const cards = d.rows.map(r => { const out = h("div", {}, h("p", { class: "note" }, "Not measured yet.")); return { r, out, e: h("article", { class: "perf" }, h("div", {}, h("h3", {}, r.name), h("p", { class: "note" }, r.use), h("details", {}, h("summary", {}, "SQL"), h("pre", { class: "code" }, r.sql))), out) }; });
  const all = h("button", { type: "button", class: "go", onclick: async () => {
    all.disabled = true;
    for (const c of cards) {
      if (!all.isConnected) return;
      fill(c.out, h("p", { class: "note" }, "Measuring…"));
      try {
        const m = await api("performance-run", { id: c.r.id }), scan = m.plan.filter(p => p.type === "ALL" && p.rows > 1000);
        fill(c.out, h("dl", { class: "times" }, [["Typical", m.p50], ["95 of 100 under", m.p95], ["Slowest", m.max]].map(([t, v]) => h("div", {}, h("dt", {}, t), h("dd", {}, `${num(v, 2)} ms`)))),
          h("p", { class: scan.length ? "warnline" : "note" }, scan.length ? `Reads the whole table ${scan.map(p => p.table).join(", ")}. An index would help.` : "Index: " + (m.plan.map(p => p.key).filter(Boolean).join(", ") || "none, the table is small") + `. ${m.runs} runs.`));
      } catch (err) { fill(c.out, h("p", { class: "warnline" }, err.message)); if (err.status === 401) break; }
    }
    all.disabled = false; all.textContent = "Measure again";
  } }, "Measure all");
  fill(main, studioTabs(), h("div", { class: "row" }, all), h("div", {}, cards.map(c => c.e)));
});
