"use strict";
/* Read-only demo: there is no server and no database here. Every answer was recorded from the real website with the small sample data. */
(() => {
  const ROLES = { admin: "Super Admin", employer: "Employer", candidate: "Candidate", guest: "Guest" };
  let role = "admin";
  try { role = sessionStorage.getItem("talentra-demo") || "admin"; } catch { /* storage is off */ }
  const asked = new URLSearchParams(location.search).get("as");
  if (ROLES[asked]) role = asked;
  if (!ROLES[role]) role = "admin";
  const real = window.fetch.bind(window), data = real("data/" + role + ".json").then(r => r.json());
  const answer = (status, body) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
  window.fetch = async (url, options) => {
    if (!String(url).startsWith("/api/")) return real(url, options);
    const d = await data, [name, query = ""] = String(url).slice(5).split("?");
    if (options?.method === "POST") {
      if (name === "sql-run") {
        const hit = d.sql[String(JSON.parse(options.body).sql).replace(/;\s*$/, "").replace(/\s+/g, " ").trim()];
        return hit ? answer(200, hit) : answer(400, { error: "This demo has no database behind it. It can show the example queries, the SQL of every KPI, and 'Query this table' for the main tables. Your own queries work when you run the project yourself." });
      }
      if (name === "language" || name === "notifications-read") return answer(200, { ok: true });
      return answer(400, { error: "This is a read-only demo. Run the project yourself to save changes." });
    }
    const q = [...new URLSearchParams(query)].sort(), key = name + (q.length ? "?" + new URLSearchParams(q) : "");
    if (key in d.get) return answer(200, d.get[key]);
    if (name === "search") return answer(200, { results: [], q: "" });
    return answer(404, { error: "This page was not recorded for the demo. Run the project yourself to see it." });
  };
  addEventListener("DOMContentLoaded", () => {
    const pick = document.createElement("select"), bar = document.createElement("div"), text = document.createElement("span"), back = document.createElement("a");
    pick.setAttribute("aria-label", "See the demo as");
    for (const [k, t] of Object.entries(ROLES)) pick.append(new Option(t, k, k === role, k === role));
    pick.onchange = () => { try { sessionStorage.setItem("talentra-demo", pick.value); } catch { /* storage is off */ } location.href = location.pathname + "?as=" + pick.value; };
    text.textContent = "Read-only demo with made-up data. You see it as"; back.href = "../"; back.textContent = "About the project";
    bar.className = "demobar"; bar.append(text, pick, back); document.body.prepend(bar);
  });
})();
