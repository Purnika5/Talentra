"use strict";
/* The pages where people do things. The server checks every permission again; hiding a button is only for clarity. */

// ---------- jobs ----------
const CATS = [["general", "General staffing"], ["professional", "Professional staffing"], ["permanent", "Permanent jobs"], ["apprentice", "Apprentice"], ["campus", "Campus and freshers"], ["consultant", "Consultant marketplace"], ["remote", "Managed remote work"]];

const home = () => show(me.id ? "Welcome to Talentra" : "Find work that fits you", "Jobs, gigs and people, all from one database.", () => api("categories"), d => {
  const q = h("input", { "aria-label": T("Job you want"), placeholder: "python developer in pune above 10 lakh", maxlength: 200 });
  hero.append(h("form", { class: "row heroform", onsubmit: e => { e.preventDefault(); location.hash = "jobs//" + encodeURIComponent(q.value.trim()); } }, q, h("button", { class: "go" }, T("Search jobs"))));
  fill(main, section("Job categories", "", h("div", { class: "cats" }, d.categories.map(c => h("a", { href: c.code === "gig" ? "#gigs" : "#jobs/" + c.code }, h("b", {}, T(c.name)), h("span", {}, T(c.about)), h("small", {}, `${num(c.n)} ${T("Open").toLowerCase()}`))))),
    !me.id && section("Join Talentra", "", h("div", { class: "cats three" },
      [["candidate", "I look for work", "Make a profile, apply and follow every step."], ["employer", "I hire people", "Post jobs and find candidates. Your company is checked first."], ["consultant", "I find people for companies", "Work on jobs that are open to consultants."]]
        .map(([k, t, s]) => h("a", { href: "#register/" + k }, h("b", {}, T(t)), h("span", {}, T(s)))))));
});

function jobs(cat, q) {
  ++turn; waiting = null;
  if (cat && !CATS.some(c => c[0] === cat)) cat = "";
  setHero(T(cat ? CATS.find(c => c[0] === cat)[1] : "Jobs"));
  fill(main, h("div", { class: "tabs" }, h("a", { href: "#jobs", "aria-current": cat ? undefined : "page" }, T("All jobs")), CATS.map(([c, t]) => h("a", { href: "#jobs/" + c, "aria-current": c === cat ? "page" : undefined }, T(t))), h("a", { href: "#gigs" }, T("Gig and project work"))),
    jobSearch(cat || "", q || ""));
}

const facts = rows => h("dl", { class: "facts" }, rows.filter(r => r[1] !== null && r[1] !== undefined && r[1] !== "").map(([a, b]) => [h("dt", {}, T(a)), h("dd", {}, b)]));

const job = id => show("Job", "", () => api("job", { id }), j => {
  setHero(j.title, [h("a", { href: "#company/" + j.org_id }, j.org), j.city ? ", " + j.city : ""], h("div", { class: "score" }, badge(j.open ? "open" : j.status === "open" ? "closed" : j.status), j.ver === "verified" && h("span", { class: "tag" }, T("Verified company"))));
  const a = j.application, saved = h("button", { type: "button", class: "small plain", onclick: async () => {
    try { j.saved = (await post("job-save", { id: j.id })).saved; saved.textContent = T(j.saved ? "Saved" : "Save job"); } catch (err) { say(err.message); }
  } }, T(j.saved ? "Saved" : "Save job"));
  let todo = "";
  if (a) todo = section("Your application", "", h("p", {}, badge(a.status), ` ${T("Applied")}: ${date(a.applied_at)} `, link("My applications", "#applications")));
  else if (!me.id && j.open) todo = section("Apply", "", h("p", {}, h("a", { href: "#login", onclick: () => { after = location.hash; } }, T("Log in")), " or ", h("a", { href: "#register/candidate" }, T("Register")), " to apply."));
  else if (me.candidate && can("job.apply")) todo = section("Apply", j.open ? "Your current resume is sent with the application." : "", j.open ? form(j.questions.map(q => ({ k: "q" + q.id, l: q.text, r: !!q.must, wide: true, max: 1000,
    t: q.options ? "select" : q.type === "number" ? "number" : "textarea", rows: 2, o: q.options && q.options.map(o => [o, o]) })), "Apply now", async v => {
    await post("apply", { id: j.id, answers: Object.fromEntries(Object.entries(v).map(([k, x]) => [k.slice(1), x])) });
    say(T("Your application was sent.")); route();
  }, saved) : [empty(T("This job no longer takes applications.")), saved]);
  else if (can("sourcing.request")) todo = section("Find people for this job", "", !j.consultant_open ? empty("This company has not opened the job to consultants.") : j.request && j.request.status !== "declined" && j.request.status !== "expired" ? h("p", {}, badge(j.request.status), " ", link("My requests", "#sourcing"))
    : j.open ? form([{ k: "message", l: "Message", t: "textarea", r: true, max: 1000, ph: "Who can you find, and how fast?" }], "Ask to source", async v => { await post("source-request", { id: j.id, ...v }); say(T("Sent")); route(); }) : empty(T("This job no longer takes applications.")));
  const fit = j.match && section("How well it fits you", "Worked out from your profile and the job. It is only a help: you can always apply.", h("p", { class: "sum" }, fitTag(j.match.score)), fitDetails(j.match), h("div", { class: "row" }, link("My profile", "#profile")));
  fill(main, h("div", { class: "pair" },
    section("About the job", "", h("p", { class: "text", lang: j.lang }, j.about)),
    section("Details", "", facts([["Salary", j.lo === null ? T("Not disclosed") : pay(j.lo, j.hi, j.cur) + " a year"], ["Experience", j.max_exp === null ? years(j.min_exp) + (j.min_exp ? "+" : "") : `${years(j.min_exp)} – ${years(j.max_exp)}`], ["Job type", j.emp], ["Workplace", j.work], ["Openings", num(j.openings)],
      ["Industry", j.industry], ["Category", j.categories.map(T).join(", ")], ["Posted", j.posted && date(j.posted)], ["Closing date", j.closes && date(j.closes)]]),
    h("ul", { class: "chips" }, j.skills.map(s => h("li", { class: "chip" + (s.must ? " on" : "") }, s.name))))), fit, todo);
});

const company = id => show("Company", "", () => api("company", { id }), o => {
  setHero(o.name, [o.industry, o.places.join(", ")].filter(Boolean).join(" · "), h("div", { class: "score" }, o.ver === "rejected" ? h("span", { class: "st off" }, "Not verified") : badge(o.ver)));
  const block = can("user.block") && me.candidate && (o.blocked ? [badge("blocked"), link("Blocked list", "#blocks")] : popup("Block this company", () => ask("Block this company", "They can no longer see your profile or contact you.", [{ k: "reason", l: "Reason", max: 500, wide: true }], "Block", async v => { await post("block", { org_id: o.id, ...v }); route(); })));
  fill(main, h("div", { class: "row" }, o.website && h("a", { href: /^https?:\/\//.test(o.website) ? o.website : "https://" + o.website, rel: "noopener noreferrer", target: "_blank" }, o.website), o.rating !== null && h("span", {}, `${num(o.rating)} of 5 (${o.source || "rating"})`), block),
    section("Jobs", "", many(o.jobs, jobCard, "Nothing here yet.")));
});

// ---------- the candidate ----------
const MINE = [["profile", "Profile"], ["resume", "Resume"], ["tests", "Self-assessment"], ["alerts", "Job alerts"], ["blocks", "Blocked"]];

const applications = () => show("My applications", "", () => api("applications"), d => {
  const steps = id => { const out = h("div", {}); return h("details", { ontoggle: async e => {
    if (!e.target.open || out.childNodes.length) return;
    try { const a = await api("application", { id }); fill(out, a.interviews.map(i => h("p", {}, badge(i.status), ` ${T("Interview")}: ${time(i.scheduled_at)}, ${label(i.mode)}`, i.place && `, ${i.place}`)), h("ol", { class: "log" }, a.history.map(x => h("li", {}, label(x.status), h("small", {}, time(x.changed_at)))))); } catch (err) { fill(out, err.message); }
  } }, h("summary", {}, T("Every step")), out); };
  fill(main, section("Applications", "", many(d.rows, a => item(h("a", { href: "#job/" + a.job_id }, a.title), [h("a", { href: "#company/" + a.org_id }, a.org), `${T("Applied")}: ${date(a.applied_at)}`, a.next_interview && `${T("Interview")}: ${time(a.next_interview)}`],
    [badge(a.status), !["joined", "rejected", "withdrawn"].includes(a.status) && act("Withdraw", "withdraw", { id: a.id }, { sure: "The company sees that you withdrew. This cannot be undone.", done: "Withdrawn" })],
    a.offer === "issued" && a.status === "offered" && h("div", { class: "box good" }, h("h3", {}, `${T("Offer")}: ${a.salary === null ? T("Not disclosed") : cash(a.salary, a.cur) + " a year"}`), h("p", {}, a.expires_at && `${T("Answer by")} ${date(a.expires_at)}`),
      h("div", { class: "row" }, act("Accept", "offer-answer", { id: a.id, accept: true }, { plain: false, sure: "The company is told that you accept.", done: "Accepted" }), act("Decline", "offer-answer", { id: a.id, accept: false }, { sure: "This ends the application.", done: "Declined" }))),
    a.offer === "accepted" && a.status === "offered" && h("p", {}, badge("accepted"), " ", T("Offer")), steps(a.id)), "You have not applied for a job yet.")),
  section("Saved jobs", "", many(d.saved, j => item(h("a", { href: "#job/" + j.id }, j.title), [j.org, j.closes && `${T("Closing date")}: ${date(j.closes)}`]), "Nothing here yet.")));
});

const LEVELS = [["beginner", "Beginner"], ["intermediate", "Intermediate"], ["advanced", "Advanced"], ["expert", "Expert"]], SPEAK = [["basic", "Basic"], ["conversational", "Conversational"], ["fluent", "Fluent"], ["native", "Native"]];
const ADD = {
  skill: ["Skills", () => [{ k: "ref_id", l: "Skill", t: "select", o: options(lists.skills), r: true }, { k: "level", l: "Level", t: "select", o: LEVELS, r: true }, { k: "years", l: "Years", t: "number", min: 0, top: 60 }]],
  experience: ["Experience", () => [{ k: "title", l: "Job title", r: true, max: 150 }, { k: "place", l: "Company", r: true, max: 200 }, { k: "start", l: "Start date", t: "date", r: true }, { k: "end", l: "End date", t: "date", hint: "Leave empty if you still work there." }, { k: "ref_id", l: "Job type", t: "select", o: options(lists.employment) }, { k: "about", l: "What you did", t: "textarea", max: 2000 }]],
  education: ["Education", () => [{ k: "place", l: "College or school", r: true, max: 200 }, { k: "ref_id", l: "Qualification", t: "select", o: options(lists.qualifications), r: true }, { k: "field", l: "Field of study", max: 150 }, { k: "start", l: "Start date", t: "date" }, { k: "end", l: "End date", t: "date" }]],
  project: ["Projects", () => [{ k: "title", l: "Project name", r: true, max: 200 }, { k: "field", l: "Your role", max: 150 }, { k: "start", l: "Start date", t: "date" }, { k: "end", l: "End date", t: "date" }, { k: "about", l: "Result", t: "textarea", max: 500, rows: 2 }]],
  accomplishment: ["Accomplishments", () => [{ k: "type", l: "Kind", t: "select", r: true, o: [["publication", "Publication"], ["patent", "Patent"], ["award", "Award"], ["volunteering", "Volunteering"], ["test_score", "Test score"]].map(([a, b]) => [a, T(b)]) }, { k: "title", l: "Title", r: true, max: 200 }, { k: "place", l: "Given by", max: 150 }, { k: "end", l: "Date", t: "date" }, { k: "about", l: "Description", t: "textarea", max: 1000, rows: 2 }]],
  language: ["Languages", () => [{ k: "ref_id", l: "Language", t: "select", o: options(lists.languages), r: true }, { k: "level", l: "Level", t: "select", o: SPEAK, r: true }]],
};
const span = r => r.s ? `${date(r.s)} – ${r.e ? date(r.e) : T("now")}` : r.e ? date(r.e) : null;
const entry = (kind, r) => [r.a, [r.b && (kind === "skill" || kind === "language" ? label(r.b) : r.b), kind === "skill" && r.c ? plural(r.c, "year") : null, kind === "accomplishment" && T(label(r.c)), span(r), kind === "skill" && r.used?.length ? `${T("Used as")}: ${[...new Set(r.used)].join(", ")}` : null].filter(Boolean)];
const usedSkills = r => r.skills?.length ? h("ul", { class: "chips" }, r.skills.map(s => h("li", { class: "chip" }, s.name))) : "";

const profile = () => show("My profile", "", () => api("profile"), d => {
  const p = d.profile;
  hero.append(h("div", { class: "score" }, `${num(p.score)} of 100 filled in · ${years(p.months)}`));
  fill(main, tabs(MINE), section("About you", "", form([{ k: "first_name", l: "First name", r: true, max: 74, val: p.first_name }, { k: "last_name", l: "Last name", max: 74, val: p.last_name }, { k: "date_of_birth", l: "Date of birth", t: "date", val: p.date_of_birth },
    { k: "city_id", l: "City", t: "select", o: options(lists.cities), val: p.city_id }, { k: "headline", l: "Headline", max: 250, val: p.headline, wide: true, ph: "Python developer with 3 years in banking" }, { k: "summary", l: "About you", t: "textarea", max: 4000, val: p.summary },
    { k: "visibility", l: "Who can see your profile", t: "select", r: true, val: p.visibility, o: [["public", "Every employer"], ["limited", "Employers, but without my name"], ["private", "Only companies I apply to"]].map(([a, b]) => [a, T(b)]) },
    { k: "resume_visibility", l: "Companies may read my resume", t: "checkbox", val: p.resume_visibility }, { k: "searchable", l: "Show me in candidate search", t: "checkbox", val: d.privacy.searchable }, { k: "show_phone", l: "Companies that download my profile may see my phone number", t: "checkbox", val: d.privacy.show_phone },
    { k: "show_email", l: "Companies that download my profile may see my email address", t: "checkbox", val: d.privacy.show_email }],
  "Save", async v => { await post("profile-save", v); say(T("Saved")); await refreshMe(); route(); })),
  h("div", { class: "pair" }, Object.entries(ADD).map(([kind, [title, fields]]) => section(title, "", many(d.lists[kind], r => item(...entry(kind, r), [kind === "experience" && d.lists.skill.length > 0 && popup("Skills used", () => ask("Skills used", `${r.a}, ${r.b}`, [{ k: "skills", l: "Skills", t: "tags", o: d.lists.skill.map(s => [s.id, s.a]), val: r.skills.map(s => s.id) }], "Save", async v => { await post("skills-used", { id: r.id, ...v }); route(); })), act("Remove", "profile-remove", { kind, id: r.id })], kind === "experience" && usedSkills(r)), "Nothing here yet."),
    popup("Add", () => ask(title, "", fields(), "Add", async v => { await post("profile-add", { kind, ...v }); route(); }))))));
});

const resume = () => show("My resume", "", () => api("resumes"), async d => {
  const now = turn, draft = await api("resume-draft"), cur = d.rows[0];
  if (now !== turn) return;
  const paper = h("pre", { class: "paper" }, cur ? cur.body : draft.body);
  fill(main, tabs(MINE), section("Make a new version", "The text comes from your profile. Change it as you like, then save. Old versions stay.", form([{ k: "title", l: "Title", r: true, max: 200, val: draft.title }, { k: "template_id", l: "Template", t: "select", r: true, o: options(d.templates), val: d.templates[0]?.id },
    { k: "body", l: "Text", t: "textarea", rows: 14, r: true, max: 20000, val: draft.body }], "Save", async v => { await post("resume-save", v); say(T("Saved")); route(); })),
  section("Current resume", "", paper, h("div", { class: "row" }, h("button", { type: "button", class: "small", onclick: () => window.print() }, T("Print or save as PDF")))),
  section("Versions", "", many(d.rows, r => item(`${r.n}. ${r.title}`, [date(r.created_at), r.now ? T("Current") : null].filter(Boolean), popup("Show", () => { paper.textContent = r.body; paper.scrollIntoView({ block: "center" }); })), "Nothing here yet.")));
});

const tests = () => show("Self-assessment", "", () => api("assessments"), d => {
  const scale = [[1, "1 – not true"], [2, "2"], [3, "3"], [4, "4"], [5, "5 – very true"]];
  fill(main, tabs(MINE), h("div", { class: "pair" }, d.tests.map(t => section(t.name.replace("Self-assessment: ", ""), "", form(t.questions.map((q, i) => ({ k: "a" + i, l: q, t: "select", r: true, o: scale, wide: true })), "Save", async v => {
    const r = await post("assessment-save", { id: t.id, answers: t.questions.map((_, i) => v["a" + i]) });
    say(`${T("Saved")}: ${r.score} / 100`); route();
  })))), section("Results", "", tableOf(["Test", "Score", "Date"], d.rows.map(r => [r.name, r.score === null ? null : `${num(r.score)} / ${num(r.top)}`, { date: r.completed_at }]))));
});

const alerts = () => show("Job alerts", "You get a notification when a new job fits.", () => api("alerts"), d => fill(main, tabs(MINE),
  section("New alert", "", form([{ k: "role_id", l: "Job", t: "select", r: true, o: options(lists.roles) }, { k: "city_id", l: "City", t: "select", o: options(lists.cities), any: T("Any city") }, { k: "often", l: "How often", t: "select", r: true, val: "instant", o: [["instant", T("At once")], ["daily", T("Every day")], ["weekly", T("Every week")]] }],
    "Add", async v => { await post("alert-add", v); route(); })),
  section("My alerts", "", many(d.rows, a => item(a.role || a.keyword || T("Any job"), [a.city || T("Any city"), label(a.often)], act("Remove", "alert-remove", { id: a.id })), "Nothing here yet."))));

const blocks = () => show("Blocked", "People and companies you block cannot see your profile or write to you.", () => Promise.all([api("blocks"), api("people-who-contacted")]), ([d, seen]) => fill(main, tabs(MINE),
  section("Blocked", "", many(d.rows, b => item(b.name, [T(b.kind), b.reason, date(b.created_at)].filter(Boolean), act("Unblock", "unblock", { id: b.id })), "Nobody is blocked.")),
  section("Who looked at my profile", "", many(seen.rows, p => item(p.name, [p.org, date(p.at)].filter(Boolean), [act("Block person", "block", { user_id: p.id }), p.org_id && act("Block company", "block", { org_id: p.org_id })]), "Nothing here yet."))));

// ---------- the company ----------
const myJobs = status => show("Our jobs", me.org ? me.org.name : "", () => api("my-jobs", status ? { status } : {}), d => {
  hero.append(h("div", { class: "score" }, me.org.ver === "rejected" ? h("span", { class: "st off" }, "Not verified") : badge(me.org.ver), can("job.post") && h("a", { class: "ghost", href: "#post-job" }, T("Post a job"))));
  fill(main, !d.verified && h("p", { class: "box careful" }, "Your company is not verified yet. You can save drafts, and publish them once an admin has verified the company."),
    h("div", { class: "tabs" }, [["", "All jobs"], ["open", "Open"], ["draft", "Draft"], ["on_hold", "Paused"], ["filled", "Filled"], ["closed", "Closed"]].map(([s, t]) => h("a", { href: "#my-jobs" + (s && "/" + s), "aria-current": s === (status || "") ? "page" : undefined }, T(t)))),
    many(d.rows, j => item(h("a", { href: "#job/" + j.id }, j.title), [j.city, `${num(j.applied)} ${T("Applied").toLowerCase()}`, j.fresh > 0 && `${num(j.fresh)} ${T("new")}`, j.closes && `${T("Closing date")}: ${date(j.closes)}`].filter(Boolean),
      [badge(j.status), link("Applicants", "#applicants/" + j.id), j.applied > 0 && link("Board", "#board/" + j.id), ["draft", "open", "on_hold"].includes(j.status) && link("Edit", "#post-job/" + j.id),
        j.status === "draft" && act("Publish", "job-status", { id: j.id, to: "open" }, { plain: false, sure: `Publishing costs ₹${d.price} from your wallet.`, done: "Published" }), j.status === "on_hold" && act("Open again", "job-status", { id: j.id, to: "open" }),
        j.status === "open" && act("Pause", "job-status", { id: j.id, to: "on_hold" }), ["open", "on_hold"].includes(j.status) && act("Close", "job-status", { id: j.id, to: "closed" }, { sure: "A closed job cannot be opened again." }),
        j.status === "draft" && act("Delete", "job-status", { id: j.id, to: "deleted" }, { sure: "The draft is removed from your list." })]), "Nothing here yet."));
});

const postJob = id => show(id ? "Edit job" : "Post a job", me.org ? me.org.name : "", () => id ? api("job-form", { id }) : Promise.resolve({ openings: 1, min_exp: 0, currency: "INR", closes: today(30), questions: [], skills: [] }), v => {
  const qs = h("div", { class: "items" }), asked = [];
  const draw = () => fill(qs, asked.map((q, i) => item(q.text, [label(q.type), q.must ? T("Required") : T("optional"), (q.options || []).join(", ")].filter(Boolean), popup("Remove", () => { asked.splice(i, 1); draw(); }))));
  const f = form([{ k: "title", l: "Job title", r: true, max: 200, val: v.title, wide: true }, { k: "role_id", l: "Job", t: "select", r: true, o: options(lists.roles), val: v.role_id }, { k: "emp_id", l: "Job type", t: "select", r: true, o: options(lists.employment), val: v.emp_id },
    { k: "work_id", l: "Workplace", t: "select", r: true, o: options(lists.work), val: v.work_id }, { k: "city_id", l: "City", t: "select", r: true, o: options(lists.cities), val: v.city_id }, { k: "openings", l: "Openings", t: "number", r: true, min: 1, val: v.openings }, { k: "closes", l: "Closing date", t: "date", r: true, val: v.closes },
    { k: "min_exp", l: "Experience from (years)", t: "number", r: true, min: 0, val: v.min_exp }, { k: "max_exp", l: "Experience to (years)", t: "number", min: 0, val: v.max_exp }, { k: "undisclosed", l: "Do not show the salary", t: "checkbox", val: v.undisclosed },
    { k: "min_salary", l: "Lowest salary a year", t: "money", r: true, val: v.min_salary, show: x => !x.undisclosed }, { k: "max_salary", l: "Highest salary a year", t: "money", r: true, val: v.max_salary, show: x => !x.undisclosed }, { k: "currency", l: "Currency", t: "select", r: true, o: CURRENCY, val: v.currency || "INR", show: x => !x.undisclosed },
    { k: "skills", l: "Skills", t: "tags", r: true, o: options(lists.skills), val: v.skills }, { k: "about", l: "Description", t: "textarea", rows: 8, r: true, max: 20000, val: v.about }, { k: "consultant_open", l: "Consultants may find people for this job", t: "checkbox", val: v.consultant_open }],
  id ? "Save" : "Publish", async (x, by) => {
    const pub = !id && !(by && by.value === "draft");
    const r = await post(id ? "job-edit" : "job-post", { ...x, id, questions: asked, publish: pub });
    say(T(pub ? "Published" : "Saved") + (r.told ? `. ${plural(r.told, "job alert")} sent.` : "")); location.hash = pub ? "job/" + r.id : "my-jobs";
  }, !id && h("button", { class: "go plain", value: "draft" }, T("Save as draft")));
  fill(main, section(id ? "Job" : "New job", id ? "" : "Publishing costs ₹100 from your wallet. Drafts are free.", f),
    id ? v.questions.length > 0 && section("Questions for applicants", "Questions cannot be changed, because answers refer to them.", many(v.questions, q => item(q.text, [label(q.type)]), "")) : section("Questions for applicants", "Up to 10.", qs, popup("Add a question", () => ask("Add a question", "", [{ k: "text", l: "Question", r: true, max: 1000, wide: true },
      { k: "type", l: "Kind of answer", t: "select", r: true, val: "yes_no", o: [["yes_no", "Yes or no"], ["number", "Number"], ["single_choice", "One from a list"], ["text", "Text"]].map(([a, b]) => [a, T(b)]) }, { k: "options", l: "Answers, one on each line", t: "textarea", r: true, show: x => x.type === "single_choice" }, { k: "must", l: "Required", t: "checkbox", val: true }],
    "Add", async q => { const o = (q.options || "").split("\n").map(x => x.trim()).filter(Boolean); if (q.type === "single_choice" && o.length < 2) throw Object.assign(new Error("Write at least 2 answers."), { field: "options" }); asked.push({ ...q, options: o }); draw(); }))));
});

function stepForm(a, to) {
  const send = async v => { await post("applicant-move", { id: a.id, to, ...v }); say(T("Saved")); route(); }, note = { k: "remark", l: "Note", max: 1000, wide: true, hint: "Only your company sees it." };
  if (to === "interview") return ask("Plan an interview", "", [{ k: "at", l: "Date and time", t: "datetime-local", r: true }, { k: "mode", l: "Kind", t: "select", r: true, val: "video", o: [["video", T("Video call")], ["in_person", T("In person")], ["phone", T("Phone")]] }, { k: "place", l: "Place or link", max: 500, wide: true, r: true, show: v => v.mode !== "phone" }, note], "Save", send);
  if (to === "offered") return ask("Make an offer", "", [{ k: "salary", l: "Salary a year", t: "money", r: true }, { k: "currency", l: "Currency", t: "select", r: true, o: CURRENCY, val: "INR" }, { k: "until", l: "Answer by", t: "date", r: true, val: today(14) }, note], "Send offer", send);
  return ask(label(to), "", [note], "Save", send);
}

const MOVES = { screening: "Start screening", shortlisted: "Shortlist", interview: "Plan interview", offered: "Make offer", joined: "Has joined", rejected: "Reject" };
const movesOf = (a, next) => (next[a.status] || []).filter(s => s !== "joined" || a.offer === "accepted");
let sortByFit = false;
const viewTabs = (id, on) => h("div", { class: "tabs" }, [["applicants", "List"], ["board", "Board"]].map(([p, t]) => h("a", { href: `#${p}/${id}`, "aria-current": p === on ? "page" : undefined }, T(t))));

/** The applicants as columns. A card is dragged to its next step, or moved with the list on the card. Steps that need facts ask for them first. */
const board = id => show("Applicants", "", () => api("applicants", { id }), d => {
  setHero(d.job.title, T("Applicants"), h("div", { class: "score" }, badge(d.job.status), h("a", { class: "ghost", href: "#my-jobs" }, T("Our jobs"))));
  const steps = ["applied", "screening", "shortlisted", "interview", "offered", "joined", "rejected"], lanes = new Map(), all = Object.values(d.counts).reduce((a, b) => a + b, 0);
  let held = null;
  const drop = () => { held = null; for (const e of lanes.values()) e.classList.remove("can", "over", "not"); };
  const card = a => { const to = movesOf(a, d.next); return h("article", { class: "person", draggable: to.length ? "true" : undefined,
    ondragstart: e => { held = { a, to }; e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", a.name); e.target.classList.add("drag"); for (const [s, l] of lanes) l.classList.add(to.includes(s) ? "can" : s === a.status ? "own" : "not"); },
    ondragend: e => { e.target.classList.remove("drag"); drop(); } },
  h("h3", {}, h("a", { href: "#candidate/" + a.candidate, draggable: "false" }, a.name)), h("p", {}, a.headline), h("div", { class: "meta" }, fitTag(a.match?.score), a.offer && a.status === "offered" && badge(a.offer)),
  to.length > 0 && h("select", { "aria-label": `${T("Move to…")} ${a.name}`, onchange: e => { const s = e.target.value; e.target.value = ""; if (s) stepForm(a, s); } }, h("option", { value: "" }, T("Move to…")), to.map(s => h("option", { value: s }, label(s))))); };
  for (const s of steps) {
    const here = d.rows.filter(a => a.status === s).sort((x, y) => (y.match?.score ?? -1) - (x.match?.score ?? -1));
    lanes.set(s, h("section", { class: "lane", "aria-label": label(s), ondragover: e => { if (held?.to.includes(s)) { e.preventDefault(); lanes.get(s).classList.add("over"); } }, ondragleave: e => { if (!lanes.get(s).contains(e.relatedTarget)) lanes.get(s).classList.remove("over"); },
      ondrop: e => { e.preventDefault(); const a = held?.to.includes(s) && held.a; drop(); if (a) stepForm(a, s); } }, h("h2", {}, label(s), h("span", {}, num(d.counts[s] || 0))), h("div", { class: "cardlist" }, here.map(card))));
  }
  fill(main, viewTabs(id, "board"), h("p", { class: "note" }, "Drag a card to its next step, or choose the step on the card. The best match is on top. The score is only a help, the decision is yours.", all > d.rows.length && ` The newest ${num(d.rows.length)} of ${num(all)} are shown.`), h("div", { class: "board" }, [...lanes.values()]));
});

const applicants = (id, step) => show("Applicants", "", () => api("applicants", { id, ...(step && { status: step }) }), d => {
  setHero(d.job.title, T("Applicants"), h("div", { class: "score" }, badge(d.job.status), h("a", { class: "ghost", href: "#my-jobs" }, T("Our jobs"))));
  const all = Object.values(d.counts).reduce((a, b) => a + b, 0), order = ["applied", "screening", "shortlisted", "interview", "offered", "joined", "rejected", "withdrawn"];
  const more = a => { const out = h("div", {}); return h("details", { ontoggle: async e => {
    if (!e.target.open || out.childNodes.length) return;
    try { const x = await api("applicant", { id: a.id }); fill(out, x.answers.length ? h("dl", { class: "facts" }, x.answers.map(q => [h("dt", {}, q.question), h("dd", {}, q.answer)])) : "", x.interviews.map(i => h("p", {}, badge(i.status), ` ${time(i.scheduled_at)}, ${label(i.mode)}`, i.place && `, ${i.place}`)),
      x.resume ? h("pre", { class: "paper" }, x.resume.body) : empty("No resume was sent."), h("ol", { class: "log" }, x.history.map(s => h("li", {}, label(s.status), h("small", {}, time(s.changed_at), s.remarks && ` · ${s.remarks}`))))); } catch (err) { fill(out, err.message); }
  } }, h("summary", {}, T("Answers, resume and steps")), out); };
  const total = step ? d.counts[step] || 0 : all;
  if (!step) d.rows.sort((x, y) => sortByFit ? (y.match?.score ?? -1) - (x.match?.score ?? -1) : 0);
  fill(main, viewTabs(id, "applicants"), !step && h("div", { class: "row" }, h("label", { class: "pick" }, h("input", { type: "checkbox", checked: sortByFit, onchange: e => { sortByFit = e.target.checked; route(); } }), T("Best match first"))), total > d.rows.length && h("p", { class: "note" }, `${num(d.rows.length)} of ${num(total)} are shown, newest first. At most 100 at a time, without deleted profiles and people who blocked your company.`), h("div", { class: "tabs" }, h("a", { href: "#applicants/" + id, "aria-current": step ? undefined : "page" }, `${T("All")} ${num(all)}`), order.filter(s => d.counts[s]).map(s => h("a", { href: `#applicants/${id}/${s}`, "aria-current": s === step ? "page" : undefined }, `${label(s)} ${num(d.counts[s])}`))),
    many(d.rows, a => item(h("a", { href: "#candidate/" + a.candidate }, a.name), [a.headline, a.city, years(a.months), `${T("Applied")}: ${date(a.applied_at)}`, a.interview && a.status === "interview" && `${T("Interview")}: ${time(a.interview)}`].filter(Boolean),
      [fitTag(a.match?.score), badge(a.status), a.offer && a.status === "offered" && badge(a.offer), movesOf(a, d.next).map(s => popup(MOVES[s], () => stepForm(a, s), s === "rejected"))], a.match && h("details", {}, h("summary", {}, T("Why this score")), h("div", { class: "body" }, fitDetails(a.match))), more(a)), "Nothing here yet."),
    d.shortlist.length ? section("Shortlist from search and consultants", "", many(d.shortlist, s => item(h("a", { href: "#candidate/" + s.candidate }, s.name), [s.headline].filter(Boolean), badge(s.status)), "")) : "");
});

/** Search for candidates. Employers, recruiters and consultants use the same page. */
let lastFind = {};
function find() {
  ++turn; waiting = null;
  setHero(T("Find candidates"), "People who are private, or who blocked you or your company, are not listed.");
  const out = h("div", { "aria-live": "polite" }), picked = new Set();
  const bulk = can("outreach.bulk_send") && h("button", { type: "button", class: "small", disabled: true, onclick: async () => {
    const js = (await api("my-jobs", { status: "open" })).rows;
    ask("Write to many", `${plural(picked.size, "person", "people")}, ₹5 each from your wallet.`, [{ k: "job_id", l: "Job", t: "select", r: true, o: js.map(j => [j.id, j.title]) }, { k: "message", l: "Message", t: "textarea", r: true, max: 1000 }], "Send", async v => {
      const r = await post("outreach", { ids: [...picked], ...v }); say(`${T("Sent")}: ${r.sent}` + (r.left_out ? `. ${r.left_out} left out, because they cannot be reached.` : ""));
    });
  } }, T("Write to many"));
  const run = async (v, before, list) => {
    lastFind = v;
    const d = await api("candidates", Object.fromEntries(Object.entries({ ...v, before }).filter(([, x]) => x)));
    if (!list) { list = h("div", { class: "items" }); picked.clear(); fill(out, bulk && h("div", { class: "row" }, bulk), list, !d.rows.length && empty(T("Nobody fits. Try fewer filters."))); }
    list.append(...d.rows.map(c => item(h("a", { href: "#candidate/" + c.id }, c.name), [c.headline, c.city, years(c.months), `${num(c.score)}% complete`].filter(Boolean), bulk && h("label", { class: "pick" }, h("input", { type: "checkbox", onchange: e => { if (e.target.checked) picked.add(c.id); else picked.delete(c.id); bulk.disabled = !picked.size; } }), T("Choose")),
      h("ul", { class: "chips" }, c.skills.map(s => h("li", { class: "chip" }, s))))));
    if (d.more) { const b = h("button", { type: "button", class: "go plain", onclick: () => { b.remove(); run(v, d.rows.at(-1).id, list).catch(err => say(err.message)); } }, T("Show more")); out.append(b); }
  };
  const f = form([{ k: "skill_id", l: "Skill", t: "select", o: options(lists.skills), any: T("Any") }, { k: "city_id", l: "City", t: "select", o: options(lists.cities), any: T("Any") }, { k: "min_exp", l: "Experience from (years)", t: "number", min: 0 }, { k: "max_exp", l: "Experience to (years)", t: "number", min: 0 }].map(x => ({ ...x, val: lastFind[x.k] || undefined })), "Search", v => run(v));
  fill(main, section("Search", "", f), out);
  run(lastFind).catch(err => fill(out, h("p", { class: "err" }, err.message)));
}

const candidate = id => show("Candidate", "", () => api("candidate", { id }), c => {
  setHero(c.name, [c.headline, c.city, years(c.months)].filter(Boolean).join(" · "));
  const buttons = [!c.open && can("candidate.download_profile") && popup(`Download profile (₹${c.price})`, () => ask("Download profile", `This costs ₹${c.price} from your wallet, once. You then see the full name, the resume, and the contact details that the person shares.`,
    [{ k: "purpose", l: "What for", t: "select", r: true, val: "shortlisting", o: [["shortlisting", T("Shortlisting")], ["interview preparation", T("Interview preparation")], ["client submission", T("Client submission")]] }], "Download", async v => { await post("candidate-download", { id: c.id, ...v }); route(); }), false),
  can("candidate.contact") && popup("Send a message", () => ask("Send a message", "The person reads it in their notifications.", [{ k: "message", l: "Message", t: "textarea", r: true, max: 1000 }], "Send", async v => { await post("candidate-contact", { id: c.id, ...v }); say(T("Sent")); })),
  me.org && can("job.edit_own_org") && popup("Add to a shortlist", async () => { const js = (await api("my-jobs", { status: "open" })).rows; ask("Add to a shortlist", "", [{ k: "job_id", l: "Job", t: "select", r: true, o: js.map(j => [j.id, j.title]) }], "Add", async v => { await post("shortlist", { id: c.id, ...v }); say(T("Saved")); route(); }); }),
  can("sourcing.request") && popup("Propose for a job", async () => { const rs = (await api("my-sourcing")).rows.filter(r => r.status === "accepted" && r.job_status === "open" && r.open); if (!rs.length) return say("No company has accepted a request of yours for an open job yet."); ask("Propose for a job", "", [{ k: "request_id", l: "Job", t: "select", r: true, o: rs.map(r => [r.id, `${r.title}, ${r.org}`]) }], "Propose", async v => { await post("propose", { id: c.id, ...v }); say(T("Sent")); }); })];
  fill(main, h("div", { class: "row" }, buttons), c.hidden && h("p", { class: "box careful" }, "This person hides their name and employers until you download the profile or they apply to your company."),
    (c.email || c.phone) && section("Contact", "", facts([["Email address", c.email], ["Phone number", c.phone]])), c.summary && section("About", "", h("p", { class: "text" }, c.summary)),
    h("div", { class: "pair" }, Object.entries(ADD).filter(([k]) => c.lists[k].length).map(([kind, [title]]) => section(title, "", many(c.lists[kind], r => item(...entry(kind, r), "", kind === "experience" && usedSkills(r)), "")))),
    c.resume && section("Resume", "", h("pre", { class: "paper" }, c.resume.body), h("div", { class: "row" }, h("button", { type: "button", class: "small", onclick: () => window.print() }, T("Print or save as PDF")))),
    c.shortlists && c.shortlists.length > 0 && section("Shortlists", "", many(c.shortlists, s => item(h("a", { href: "#applicants/" + s.id }, s.title), "", badge(s.status)), "")));
});

const yesNo = (path, id) => [act("Accept", path, { id, accept: true }, { plain: false }), act("Decline", path, { id, accept: false })];
const consultants = () => show("Consultants", "Consultants who want to find people for jobs you opened to them.", () => api("consultant-requests"), d => fill(main,
  section("Requests", "", many(d.rows, r => item(r.name, [h("a", { href: "#job/" + r.job_id }, r.title), date(r.created_at), r.message].filter(Boolean), r.status === "requested" ? yesNo("consultant-answer", r.id) : badge(r.status)), "Nothing here yet.")),
  section("People they propose", "Accepting puts the person on the shortlist of the job.", many(d.people, p => item(h("a", { href: "#candidate/" + p.candidate }, p.headline || T("Candidate")), [p.city, years(p.months), d.rows.find(r => r.id === p.request)?.title].filter(Boolean), p.status === "proposed" ? yesNo("proposal-answer", p.id) : badge(p.status)), "Nothing here yet."))));

const sourcing = () => show("My requests", "Jobs where a company lets you find people.", () => api("my-sourcing"), d => fill(main, h("div", { class: "row" }, link("Jobs open to consultants", "#jobs/consultant"), link("Find candidates", "#find")),
  many(d.rows, r => item(h("a", { href: "#job/" + r.job_id }, r.title), [r.org, date(r.created_at), r.message].filter(Boolean), r.invited && r.status === "requested" ? yesNo("invite-answer", r.id) : badge(r.status),
    ...d.people.filter(p => p.request === r.id).map(p => h("p", {}, badge(p.status), " ", h("a", { href: "#candidate/" + p.candidate }, p.headline || T("Candidate"))))), "Nothing here yet.")));

const team = () => show("Team", me.org ? me.org.name : "", () => api("team"), d => {
  const l = d.licence, cc = options(lists.countries, "code");
  fill(main, l ? section("Licence", "", facts([["Plan", l.plan], ["Seats", `${num(l.used)} of ${num(l.max_users)} used`], ["Devices for each person", num(l.devices)], ["Status", badge(l.st)]])) : empty("Your company has no licence."),
    section("People", "", many(d.people, p => item(p.name, [label(p.role), p.admin && T("Account admin"), p.seen && `${T("Last login")}: ${date(p.seen)}`].filter(Boolean), p.id !== me.id && act("Remove", "team-remove", { id: p.id }, { sure: "They lose access at once, on every device. Their seat becomes free." })), "Nothing here yet.")),
    section("Add a recruiter", "Give them the password yourself. They can change it after logging in.", form([{ k: "name", l: "Name", r: true, max: 150 }, { k: "email", l: "Email address", t: "email", r: true, max: 254 }, { k: "country", l: "Country", t: "select", r: true, o: cc, val: "IN" }, { k: "phone", l: "Phone number", t: "tel", r: true }, { k: "password", l: "Password", t: "password", r: true, auto: "new-password", hint: "At least 10 characters" }],
      "Add", async v => { await post("team-add", v); say(T("Saved")); route(); })));
});

const students = () => show("Students", "", () => api("students"), d => {
  setHero(d.college, "Students who name this college in their education and allow others to see their profile.");
  fill(main, h("div", { class: "row" }, link("Campus and freshers", "#jobs/campus"), link("College numbers", "#numbers/college")), many(d.rows, s => item(s.name, [s.field, s.headline, s.city, s.until && date(s.until), `${num(s.applied)} ${T("Applied").toLowerCase()}`, s.offers > 0 && plural(s.offers, "offer")].filter(Boolean),
    popup("Send a message", () => ask("Send a message", "", [{ k: "message", l: "Message", t: "textarea", r: true, max: 1000 }], "Send", async v => { await post("candidate-contact", { id: s.id, ...v }); say(T("Sent")); }))), "No student has named this college on their profile yet."));
});

// ---------- gigs ----------
const UNIT = { fixed: "fixed price", hourly: "an hour", daily: "a day", project: "for the project" };
const gigPay = (p, cur, u) => p === null ? T("Not disclosed") : `${cash(p, cur)} ${T(UNIT[u] || u)}`;
const when = (a, b) => `${time(a)} – ${time(b)}`;

const gigs = q => show("Gig and project work", "Short work with a start, an end and a price.", () => api("gigs", q ? { q } : {}), d => {
  const box = h("input", { "aria-label": T("Search"), value: q || "", placeholder: T("Search"), maxlength: 80 }), list = h("div", { class: "items" });
  const card = g => item(g.title, [h("a", { href: "#company/" + g.org_id }, g.org), when(g.starts_at, g.ends_at)], [h("b", {}, gigPay(g.price, g.cur, g.unit)), g.mine ? badge(g.mine) : me.gig ? popup("Apply", () => ask(g.title, when(g.starts_at, g.ends_at), [{ k: "price", l: "Your price", t: "money", r: true, val: g.price }, { k: "currency", l: "Currency", t: "select", r: true, o: CURRENCY, val: g.cur },
    { k: "message", l: "Message", t: "textarea", max: 1000, rows: 3 }], "Apply", async v => { await post("gig-apply", { id: g.id, ...v }); say(T("Your application was sent.")); route(); }), false) : ""], h("p", { class: "text" }, g.about));
  const add = x => { list.append(...x.rows.map(card)); if (x.more) { const b = h("button", { type: "button", class: "go plain", onclick: async () => { b.remove(); try { add(await api("gigs", { q: q || "", offset: list.children.length })); } catch (err) { say(err.message); } } }, T("Show more")); list.after(b); } };
  fill(main, can("gig.apply") && h("div", { class: "row" }, me.gig ? link("My gig work", "#gig-profile") : link("Start with gig work", "#gig-profile")), h("form", { class: "row", onsubmit: e => { e.preventDefault(); location.hash = "gigs/" + encodeURIComponent(box.value.trim()); } }, box, h("button", { class: "go" }, T("Search"))), h("div", {}, list), !d.rows.length && empty(T("No open gigs right now.")));
  add(d);
});

const gigProfile = () => show("My gig work", "Your gig profile is separate from your candidate profile.", () => api("gig-profile"), d => {
  if (!d.profile) return fill(main, section("Start with gig work", "Offer services by the hour, by the day or for a fixed price.", act("Make a gig profile", "gig-start", {}, { plain: false, then: async () => { await refreshMe(); route(); } })));
  const p = d.profile, cur = { k: "currency", l: "Currency", t: "select", r: true, o: CURRENCY, val: "INR" };
  if (p.rating !== null) hero.append(h("div", { class: "score" }, `${num(p.rating)} of 5 stars`));
  fill(main, h("div", { class: "row" }, link("Find gigs", "#gigs")), section("Profile", "", form([{ k: "about", l: "About your work", t: "textarea", max: 4000, val: p.about }, { k: "rate", l: "Usual rate", t: "money", val: p.rate }, { ...cur, val: p.cur || "INR" }, { k: "active", l: "I am looking for gigs", t: "checkbox", val: p.active }], "Save", async v => { await post("gig-profile-save", v); say(T("Saved")); route(); })),
    h("div", { class: "pair" }, section("Services", "", many(d.services, s => item(s.name, [gigPay(s.rate, s.cur, s.unit), s.about].filter(Boolean), act("Remove", "gig-service-remove", { id: s.id })), "Nothing here yet."),
      popup("Add", () => ask("Services", "", [{ k: "name", l: "Service", r: true, max: 180 }, { k: "rate", l: "Rate", t: "money", r: true }, cur, { k: "unit", l: "How you charge", t: "select", r: true, val: "hourly", o: ["fixed", "hourly", "daily"].map(u => [u, T(UNIT[u])]) }, { k: "about", l: "Description", t: "textarea", max: 1000, rows: 3 }], "Add", async v => { await post("gig-service-add", v); route(); }))),
    section("When I can work", "", many(d.times, t => item(when(t.start, t.end), "", [badge(t.status), act("Remove", "gig-time-remove", { id: t.id })]), "Nothing here yet."),
      popup("Add", () => ask("When I can work", "", [{ k: "start", l: "Start", t: "datetime-local", r: true }, { k: "end", l: "End", t: "datetime-local", r: true }, { k: "status", l: "Status", t: "select", r: true, val: "available", o: [["available", T("Available")], ["tentative", T("Maybe")], ["unavailable", T("Not available")]] }], "Add", async v => { await post("gig-time-add", v); route(); })))),
    section("Applications and work", "Payment happens in the partner system, under the reference shown here.", many(d.work, w => item(w.title, [w.org, when(w.starts_at, w.ends_at), cash(w.price, w.cur), w.ref, w.earned !== null && `${T("Earned")}: ${cash(w.earned, w.cur)}`, w.rating && `${w.rating} of 5 stars`, w.review].filter(Boolean),
      [badge(w.job || w.status), w.status === "applied" && act("Withdraw", "gig-withdraw", { id: w.id })]), "Nothing here yet.")));
});

const myGigs = () => show("Our gigs", me.org ? me.org.name : "", () => api("my-gigs"), d => {
  const apps = g => d.applications.filter(a => a.gig === g.id);
  hero.append(h("div", { class: "score" }, h("button", { class: "ghost", onclick: () => ask("Post a gig", "", [{ k: "title", l: "Title", r: true, max: 200, wide: true }, { k: "start", l: "Start", t: "datetime-local", r: true }, { k: "end", l: "End", t: "datetime-local", r: true }, { k: "price", l: "Price", t: "money", r: true }, { k: "currency", l: "Currency", t: "select", r: true, o: CURRENCY, val: "INR" },
    { k: "unit", l: "How you pay", t: "select", r: true, val: "fixed", o: Object.entries(UNIT).map(([a, b]) => [a, T(b)]) }, { k: "about", l: "Description", t: "textarea", r: true, max: 20000 }], "Post", async v => { await post("gig-post", v); say(T("Published")); route(); }) }, T("Post a gig"))));
  fill(main, many(d.rows, g => item(g.title, [when(g.starts_at, g.ends_at), gigPay(g.price, g.cur, g.unit)], [badge(g.status), g.status === "open" && act("Cancel gig", "gig-cancel", { id: g.id }, { sure: "Everyone who applied is told." })],
    apps(g).map(a => item(a.name, [cash(a.price, a.cur), a.stars !== null && `${num(a.stars)} of 5 stars`, a.message, a.ref].filter(Boolean), [a.lists && badge(a.lists), badge(a.job || a.status), g.status === "open" && a.status === "applied" && [act("Accept", "gig-answer", { id: a.id, accept: true }, { plain: false }), act("Reject", "gig-answer", { id: a.id, accept: false })],
      ["accepted", "in_progress"].includes(a.job) && act("Work is finished", "gig-finish", { id: a.assignment }), a.job === "completed" && (a.rating ? `${a.rating} of 5` : popup("Rate", () => ask("Rate", a.name, [{ k: "rating", l: "Stars", t: "select", r: true, o: [5, 4, 3, 2, 1].map(n => [n, "★".repeat(n)]) }, { k: "review", l: "Review", t: "textarea", max: 1000, rows: 3 }], "Save", async v => { await post("gig-rate", { id: a.assignment, ...v }); route(); }))),
      a.lists !== "favourite" && act("Favourite", "gig-list", { worker: a.worker, kind: "favourite" }), a.lists !== "blacklist" && act("Blacklist", "gig-list", { worker: a.worker, kind: "blacklist" }, { sure: "They can no longer see or apply to your gigs." })]))), "Nothing here yet."),
  section("My lists", "", many(d.lists, l => item(l.name, "", [badge(l.kind), act("Remove", "gig-list", { worker: l.worker, kind: "none" })]), "Nothing here yet.")));
});

// ---------- wallet, notifications, support, account ----------
const REF = { payment_order: "Money added", profile_download_history: "Profile download", outreach_batch: "Messages to many", job_requirement: "Job posting" };
const wallet = () => show("Wallet", "", () => api("wallet"), d => {
  const w = d.wallet, key = crypto.randomUUID ? crypto.randomUUID() : Date.now() + "-" + Math.random().toString(36).slice(2) + Math.random().toString(36).slice(2);
  setHero(cash(w.balance, w.cur), T("in your wallet"));
  fill(main, d.can_add ? section("Add money", "This is a test payment. No real money moves, and the site never asks for card or bank details.", form([{ k: "amount", l: "Amount (100 to 100,000)", t: "money", r: true, val: 1000 }, d.team.length > 0 && { k: "for", l: "Whose wallet", t: "select", any: T("My own"), o: options(d.team) }].filter(Boolean), "Test payment", async v => { await post("wallet-add", { ...v, key }); say(T("Saved")); route(); }))
    : h("p", { class: "note" }, "Ask your account admin to add money to your wallet."),
  h("div", { class: "pair" }, section("What things cost", "", facts([["Post a job", "₹" + d.prices.job_posting], ["Download a profile", "₹" + d.prices.profile_download], ["Write to many, each person", "₹" + d.prices.bulk_outreach]])),
    section("Invoices", "", tableOf(["Number", "Date", "Amount"], d.invoices.map(i => [i.number, { date: i.at }, { cash: i.amount, cur: i.cur }])))),
  section("Entries", "Entries are never changed or deleted. A mistake is corrected with a new entry.", tableOf(["What", "Date", "Amount"], d.rows.map(r => [T(r.kind === "reversal" ? "Money back" : REF[r.ref] || label(r.ref || r.kind)), { time: r.at }, { cash: r.kind === "debit" ? -r.amount : r.amount, cur: r.cur }]))));
});

const notifications = () => show("Notifications", "", () => api("notifications"), async d => {
  fill(main, many(d.rows, n => item(n.page ? h("a", { href: "#" + n.page }, n.title) : n.title, [time(n.at)], [!n.seen && badge("new"), me.candidate && n.sender && act("Block person", "block", { user_id: n.sender }, { sure: "They can no longer see your profile or write to you.", done: "Blocked" }), me.candidate && n.company && act("Block company", "block", { org_id: n.company }, { sure: "They can no longer see your profile or write to you.", done: "Blocked" })], n.text && h("p", { class: "text" }, n.text)), "Nothing here yet."));
  if (d.rows.some(n => !n.seen)) { await post("notifications-read"); me.unread = 0; drawNav(); }
});

const support = () => show("Help and support", "", () => Promise.all([api("faqs", { lang: me.lang }), me.id ? api("tickets") : null]), ([f, t]) => fill(main,
  section("Questions and answers", "", f.rows.map(q => h("details", {}, h("summary", {}, q.question), h("p", {}, q.answer)))),
  t && section("Ask support", "", form([{ k: "subject", l: "Subject", r: true, max: 200 }, { k: "priority", l: "How urgent", t: "select", r: true, val: "normal", o: ["low", "normal", "high", "urgent"].map(p => [p, label(p)]) }, { k: "text", l: "What happened", t: "textarea", r: true, max: 5000 }], "Send", async v => { await post("ticket-add", v); say(T("Sent")); route(); })),
  t && section("My tickets", "", many(t.rows, x => item(x.subject, [date(x.created_at), label(x.priority)], badge(x.status), h("p", { class: "text" }, x.text)), "Nothing here yet."))));

const WHY = { bad_password: "Wrong password", device_limit_reached: "Too many devices", account_locked: "Locked for 15 minutes", mfa_failed: "Second step failed" };
const account = () => show("My account", "", () => api("account"), d => {
  const u = d.user, market = d.consents.find(c => c.kind === "marketing_communication"), on = !!market && !!market.granted && !market.withdrawn_at, own = !me.org && !me.staff;
  setHero(u.name, d.roles.join(", "));
  fill(main, h("div", { class: "pair" }, section("Account", "", facts([["Email address", u.email], ["Phone number", u.phone], ["Member since", date(u.created_at)]])),
    section("Password", "", form([{ k: "old", l: "Current password", t: "password", r: true, auto: "current-password" }, { k: "password", l: "New password", t: "password", r: true, auto: "new-password", hint: "At least 10 characters" }], "Change", async v => { await post("password", v); say(T("Saved")); route(); }))),
  section("Signed in now", `Your plan allows ${plural(d.limit, "device")} at the same time.`, many(d.sessions, s => item(s.device || "Device", [s.here ? T("This device") : `${T("Last used")}: ${time(s.seen)}`], act("End", "session-end", { id: s.id }, { then: async () => { await refreshMe(); route(); } })), "")),
  h("div", { class: "pair" }, section("Known devices", "", many(d.devices.slice(0, 10), x => item(x.device || "Device", [date(x.registered_at)], act("Remove", "device-remove", { id: x.id }, { sure: "The device is signed out and has to register again.", then: async () => { await refreshMe(); route(); } })), "Nothing here yet.")),
    section("Last logins", "", tableOf(["Date", "Result"], d.logins.map(l => [{ time: l.attempted_at }, l.success ? T("Worked") : T(WHY[l.reason] || "Refused")])))),
  h("div", { class: "pair" }, section("Messages", "", form([{ k: "email_enabled", l: "Email", t: "checkbox", val: u.email_enabled }, { k: "sms_enabled", l: "SMS", t: "checkbox", val: u.sms_enabled }, { k: "push_enabled", l: "Notifications on this site", t: "checkbox", val: u.push_enabled }], "Save", async v => { await post("preferences", v); say(T("Saved")); })),
    section("Consent", "Marketing messages are optional. You can change this at any time.", h("p", {}, badge(on ? "active" : "declined"), " ", act(on ? "Stop marketing" : "Allow marketing", "marketing", { granted: !on })))),
  own && section("Delete account", "Nobody can find you any more, and you cannot log in again. Records that the law requires are kept for the retention period.", popup("Delete my account", () => ask("Delete my account", "This cannot be undone here.", [{ k: "password", l: "Password", t: "password", r: true }], "Delete my account", async v => { await post("account-delete", v); await refreshMe(); location.hash = "home"; }))));
});

// ---------- login and registration ----------
const enter = async () => { await refreshMe(); const to = after || "#" + start(); after = null; if (location.hash === to) route(); else location.hash = to; };

const login = () => show("Log in", "", () => api("demo"), d => {
  const f = form([{ k: "email", l: "Email address", t: "email", r: true, max: 254, auto: "username", wide: true }, { k: "password", l: "Password", t: "password", r: true, auto: "current-password", wide: true }], "Log in", async v => {
    try { await post("login", v); } catch (err) {
      if (err.code !== "device_limit") throw err;
      return ask("Too many devices", err.message + " End the oldest one and log in here?", [], "End the oldest and log in", async () => { await post("login", { ...v, end_oldest: true }); await enter(); });
    }
    await enter();
  }, h("a", { href: "#register" }, T("Register")));
  fill(main, h("div", { class: "pair" }, section("Your account", "", f), d.rows.length > 0 && section("Demo accounts", "Click one, then log in. Any password works in this demo.", h("div", { class: "demo" }, d.rows.map(x => h("button", { type: "button", onclick: () => { f.elements.email.value = x.email; f.elements.password.value = "demo"; f.elements.password.focus(); } }, h("b", {}, x.role), h("span", {}, x.about)))))));
});

function register(kind) {
  ++turn; waiting = null;
  const kinds = [["candidate", "Candidate"], ["employer", "Employer"], ["consultant", "Consultant"]];
  if (!kinds.some(k => k[0] === kind)) kind = "candidate";
  setHero(T("Register"), "Recruiters are added by the account admin of their company. Placement officers and admins get their account from Talentra.");
  const tax = c => Object.entries(lists.tax[c] || {}), allTax = [...new Map(Object.values(lists.tax).flatMap(Object.entries)).entries()], cities = options(lists.cities);
  const base = [{ k: "email", l: "Email address", t: "email", r: true, max: 254, auto: "email" }, { k: "country", l: "Country", t: "select", r: true, o: lists.countries.map(c => [c.code, `${c.name} (${c.phone})`]), val: "IN" }, { k: "phone", l: "Phone number", t: "tel", r: true, auto: "tel-national", ph: "98765 43210" }, { k: "password", l: "Password", t: "password", r: true, auto: "new-password", hint: "At least 10 characters" }];
  const own = { candidate: [{ k: "first_name", l: "First name", r: true, max: 74 }, { k: "last_name", l: "Last name", max: 74 }, ...base, { k: "city_id", l: "City", t: "select", o: cities }, { k: "gig", l: "I also want gig work", t: "checkbox" }], consultant: [{ k: "name", l: "Your name", r: true, max: 150, wide: true }, ...base],
    employer: [{ k: "name", l: "Your name", r: true, max: 150 }, { k: "company", l: "Company name", r: true, max: 200 }, ...base, { k: "industry_id", l: "Industry", t: "select", r: true, o: options(lists.industries) }, { k: "city_id", l: "City", t: "select", r: true, o: cities }, { k: "address", l: "Address", max: 500 }, { k: "website", l: "Website", max: 255, ph: "https://" },
      { k: "tax_type", l: "Registration number", t: "select", r: true, o: allTax, hint: "India: GSTIN or CIN. United States: EIN. United Kingdom: company number." }, { k: "tax_number", l: "Number", r: true, max: 30, hint: "Only a coded form and the last 4 characters are stored." }] }[kind];
  fill(main, h("div", { class: "tabs" }, kinds.map(([k, t]) => h("a", { href: "#register/" + k, "aria-current": k === kind ? "page" : undefined }, T(t)))), section(kinds.find(k => k[0] === kind)[1], "", form([...own, { k: "terms", l: "I agree to the terms and the privacy policy", t: "checkbox" }, { k: "marketing", l: "Talentra may send me marketing messages", t: "checkbox" }], "Register", async v => {
    await post("register", { ...v, kind, lang: me.lang }); await enter();
  })));
}

// ---------- admins ----------
const orgs = (status = "pending", q = "") => show("Companies", "", () => api("orgs", q ? { q } : { status }), d => {
  const box = h("input", { "aria-label": T("Company name"), placeholder: T("Company name"), value: q, maxlength: 80 });
  fill(main, h("form", { class: "row", onsubmit: e => { e.preventDefault(); location.hash = box.value.trim() ? "orgs/find/" + encodeURIComponent(box.value.trim()) : "orgs"; } }, box, h("button", { class: "go" }, T("Search"))),
    h("div", { class: "tabs" }, ["pending", "verified", "rejected", "expired"].map(s => h("a", { href: "#orgs/" + s, "aria-current": !q && s === status ? "page" : undefined }, s === "rejected" ? "Rejected" : label(s)))),
    many(d.rows, o => item(h("a", { href: "#company/" + o.id }, o.name), [label(o.kind), o.industry, date(o.created_at), o.ids.map(i => `${i.kind} ${i.end ? "•••• " + i.end : "(coded)"}`).join(", ")].filter(Boolean),
      [o.ver === "rejected" ? h("span", { class: "st off" }, "Rejected") : badge(o.ver), o.st !== "active" && badge(o.st), o.ver !== "verified" && act("Verify", "org-verify", { id: o.id, to: "verified" }, { plain: false, sure: `${o.name} can then publish jobs.`, done: "Verified" }), o.ver !== "rejected" && popup("Reject", () => ask("Reject", o.name, [{ k: "reason", l: "Reason", r: true, max: 500, wide: true }], "Reject", async v => { await post("org-verify", { id: o.id, to: "rejected", ...v }); route(); })),
        o.st === "active" ? popup("Suspend", () => ask("Suspend", o.name, [{ k: "reason", l: "Reason", r: true, max: 500, wide: true }], "Suspend", async v => { await post("org-status", { id: o.id, to: "suspended", ...v }); route(); })) : act("Activate", "org-status", { id: o.id, to: "active" })]), "Nothing here yet."));
});

const users = (q = "") => show("Users", "Search by name, full email address, phone number with + or user number.", () => api("users", { q }), d => {
  const box = h("input", { "aria-label": T("Search"), value: q, maxlength: 254 });
  fill(main, h("form", { class: "row", onsubmit: e => { e.preventDefault(); location.hash = "users/" + encodeURIComponent(box.value.trim()); } }, box, h("button", { class: "go" }, T("Search"))),
    q && many(d.rows, u => item(u.name, [u.roles, u.email, `#${u.id}`, u.seen && `${T("Last login")}: ${date(u.seen)}`].filter(Boolean), [badge(u.st), link("Numbers", "#numbers/account/" + u.id), link("Audit trail", "#audit/" + u.id), u.id !== me.id && (u.st === "active" ? popup("Suspend", () => ask("Suspend", u.name, [{ k: "reason", l: "Reason", r: true, max: 500, wide: true }], "Suspend", async v => { await post("user-status", { id: u.id, to: "suspended", ...v }); route(); })) : act("Activate", "user-status", { id: u.id, to: "active" }))]), "Nobody found."));
});

const audit = (actor = "") => show("Audit trail", "Newest first. Entries can only be added, never changed.", () => api("audit", actor ? { actor } : {}), d => {
  const list = h("div", {}), add = x => {
    list.append(tableOf(["When", "Who", "Action", "Record", "Result", "Details"], x.rows.map(r => [{ time: r.at }, r.name ? `${r.name} (#${r.actor})` : "–", r.action, `${r.entity}${r.record ? " " + r.record : ""}`, label(r.outcome), [r.ip, r.details && Object.entries(r.details).filter(([, v]) => v !== null).map(([k, v]) => `${k}: ${v}`).join(", ")].filter(Boolean).join(" · ")])));
    if (x.rows.length === 50) { const b = h("button", { type: "button", class: "go plain", onclick: async () => { b.remove(); try { add(await api("audit", { ...(actor && { actor }), before: x.rows.at(-1).id })); } catch (err) { say(err.message); } } }, T("Show more")); list.append(b); }
  };
  fill(main, actor && h("div", { class: "row" }, `User #${actor}`, link("Show all", "#audit")), h("div", { class: "scroll" }, list)); add(d);
});

const allTickets = (status = "open") => show("Support tickets", "", () => api("all-tickets", { status }), d => fill(main, h("div", { class: "tabs" }, ["open", "in_progress", "resolved", "closed"].map(s => h("a", { href: "#all-tickets/" + s, "aria-current": s === status ? "page" : undefined }, label(s)))),
  many(d.rows, t => item(t.subject, [t.name, date(t.created_at), label(t.priority)], [t.status === "open" && act("Take it", "ticket-status", { id: t.id, to: "in_progress" }), ["open", "in_progress"].includes(t.status) && popup("Answer", () => ask("Answer", t.subject, [{ k: "reply", l: "Answer", t: "textarea", r: true, max: 1000 }], "Send", async v => { await post("ticket-status", { id: t.id, to: "resolved", ...v }); route(); })),
    t.status === "resolved" && act("Close", "ticket-status", { id: t.id, to: "closed" })], h("p", { class: "text" }, t.text)), "Nothing here yet.")));

const MASTER = [["city", "City"], ["job_role", "Job"], ["skill", "Skill"], ["industry", "Industry"], ["qualification", "Qualification"]];
const master = (table = "city") => show("Fixed lists", "Forms only offer entries that are switched on.", () => api("master", { table }), d => fill(main, h("div", { class: "tabs" }, MASTER.map(([k, t]) => h("a", { href: "#master/" + k, "aria-current": k === table ? "page" : undefined }, T(t)))),
  many(d.rows, r => item(r.name, "", [!r.active && badge("closed"), act(r.active ? "Switch off" : "Switch on", "master-switch", { table, id: r.id, on: !r.active })]), "Nothing here yet.")));
