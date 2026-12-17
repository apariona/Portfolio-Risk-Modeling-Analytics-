// Answer each request in tests/browser_engine/requests.json with the browser engine (Pyodide in Node, the same
// WebAssembly build browsers use). Usage: node run_pyodide.mjs <engine.zip> <requests.json> <out.json>
import { loadPyodide } from "pyodide";
import fs from "fs";

const [zip, reqs, out] = process.argv.slice(2);
const py = await loadPyodide();
await py.loadPackage(["numpy", "pandas", "pydantic"], { messageCallback: () => {} });
py.unpackArchive(new Uint8Array(fs.readFileSync(zip)), "zip", { extractDir: "/home/pyodide/blackswan" });
py.runPython(`import os, sys
os.environ["BLACKSWAN_DATA"] = "synthetic"
sys.path.insert(0, "/home/pyodide/blackswan")
import bridge`);
const handle = py.globals.get("bridge").handle;
const results = [];
for (const [method, path, body] of JSON.parse(fs.readFileSync(reqs, "utf8"))) {
  const r = handle(method, path, body == null ? "" : JSON.stringify(body));
  const [status, text] = r.toJs();
  r.destroy();
  results.push({ status, body: JSON.parse(text) });
}
fs.writeFileSync(out, JSON.stringify(results));
console.log(`browser engine answered ${results.length} requests`);
