/* Python (Pyodide) with the website's code and the sample database. */
import { loadPyodide } from "./pyodide.mjs";
let answer = null;
const bytes = async name => { const r = await fetch(new URL(name, import.meta.url)); if (!r.ok) throw new Error(name + " is missing"); return r; };
async function start({ email, agent, log }) {
  const [py, site, extra, db] = await Promise.all([
    loadPyodide({ indexURL: new URL("./", import.meta.url).href }), bytes("site.zip").then(r => r.arrayBuffer()), bytes("extra.json").then(r => r.text()),
    bytes("database.bin").then(r => new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer())]);
  py.FS.mkdir("/demo");
  py.unpackArchive(site, "zip", { extractDir: "/demo" });
  py.FS.writeFile("/demo/extra.json", extra); py.FS.writeFile("/demo/demo.sqlite", new Uint8Array(db));
  py.globals.set("agent", agent);
  answer = py.runPython("import sys; sys.path.insert(0, '/demo'); import engine; engine.Demo.agent = agent; demo = engine.Demo('/demo'); demo.answer");
  const run = m => JSON.parse(answer(JSON.stringify(m)));
  if (email) run({ method: "POST", name: "__as", q: { email } });
  for (const m of log) run(m);
}
let line = Promise.resolve();
onmessage = e => { line = line.then(async () => {
  const { id, start: s, call } = e.data;
  try { postMessage({ id, out: s ? (await start(s), true) : JSON.parse(answer(JSON.stringify(call))) }); } catch (err) { console.error(err); postMessage({ id, error: String(err.message || err) }); }
}); };
