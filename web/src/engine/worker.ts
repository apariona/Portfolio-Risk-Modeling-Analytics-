/// <reference lib="webworker" />
/* Runs the unchanged Python engine (blackswan/ and api/) in the visitor's browser with Pyodide, off the main
 * thread. Requests are answered one at a time; a request cancelled before it starts is skipped. */

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";   // Python 3.12, NumPy 2.0, pandas 2.2.3 (D-023)

type Msg =
  | { type: "init"; engineUrl: string }
  | { type: "req"; id: number; method: string; path: string; body: string }
  | { type: "cancel"; id: number };

interface PyProxy { toJs(): [number, string]; destroy(): void }
interface Pyodide {
  loadPackage(names: string[], opts?: { messageCallback?: (m: string) => void }): Promise<void>;
  unpackArchive(buf: ArrayBuffer, format: string, opts: { extractDir: string }): void;
  runPython(code: string): unknown;
  globals: { get(name: string): { handle: (m: string, p: string, b: string) => PyProxy } };
}

const post = (m: unknown) => (self as unknown as DedicatedWorkerGlobalScope).postMessage(m);
const stage = (text: string, step: number) => post({ type: "progress", text, step, steps: 4 });

let handle: ((m: string, p: string, b: string) => PyProxy) | null = null;
const queue: { id: number; method: string; path: string; body: string }[] = [];
const cancelled = new Set<number>();
let busy = false;

async function boot(engineUrl: string) {
  try {
    stage("Downloading the Python runtime", 1);
    const { loadPyodide } = await import(/* @vite-ignore */ `${PYODIDE}pyodide.mjs`);
    const py: Pyodide = await loadPyodide({ indexURL: PYODIDE });
    stage("Loading NumPy and pandas", 2);
    await py.loadPackage(["numpy", "pandas", "pydantic"], { messageCallback: () => {} });
    stage("Loading the Black Swan engine", 3);
    const res = await fetch(engineUrl);
    if (!res.ok) throw new Error(`Engine package not found (${res.status}).`);
    py.unpackArchive(await res.arrayBuffer(), "zip", { extractDir: "/home/pyodide/blackswan" });
    py.runPython(`import os, sys
os.environ["BLACKSWAN_DATA"] = "synthetic"
sys.path.insert(0, "/home/pyodide/blackswan")
import bridge`);
    handle = py.globals.get("bridge").handle;
    stage("Generating the synthetic market", 4);
    post({ type: "ready" });
    pump();
  } catch (e) {
    post({ type: "fatal", message: e instanceof Error ? e.message : String(e) });
  }
}

function pump() {
  if (busy || !handle) return;
  // The three-generator comparison is a side panel: anything the visitor is waiting on goes first.
  const i = queue.findIndex((q) => q.path !== "/api/scenario/generators");
  const next = queue.splice(i >= 0 ? i : 0, 1)[0];
  if (!next) return;
  if (cancelled.delete(next.id)) { pump(); return; }
  busy = true;
  try {
    const r = handle(next.method, next.path, next.body);
    const [status, text] = r.toJs();
    r.destroy();
    post({ type: "res", id: next.id, status, text });
  } catch (e) {
    post({ type: "res", id: next.id, status: 500, text: JSON.stringify({ detail: e instanceof Error ? e.message : String(e) }) });
  }
  busy = false;
  setTimeout(pump, 0);     // let cancellations that arrived meanwhile be processed first
}

self.onmessage = (ev: MessageEvent<Msg>) => {
  const m = ev.data;
  if (m.type === "init") boot(m.engineUrl);
  else if (m.type === "cancel") cancelled.add(m.id);
  else { queue.push(m); pump(); }
};
