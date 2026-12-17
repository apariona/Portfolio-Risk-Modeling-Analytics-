/* The browser engine (GitHub Pages build): the same API, answered by Python running in a Web Worker. */
import { useEffect, useState } from "react";

export const IN_BROWSER = import.meta.env.VITE_ENGINE === "browser";

export interface EngineStatus { text: string; step: number; steps: number; ready: boolean; error?: string }
let status: EngineStatus = { text: "Starting", step: 0, steps: 4, ready: false };
const listeners = new Set<(s: EngineStatus) => void>();
const setStatus = (s: Partial<EngineStatus>) => { status = { ...status, ...s }; listeners.forEach((f) => f(status)); };

let worker: Worker | null = null;
let seq = 0;
const pending = new Map<number, { resolve: (r: { status: number; text: string }) => void; reject: (e: unknown) => void }>();

function engine() {
  if (worker) return worker;
  worker = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });
  worker.onmessage = (ev) => {
    const m = ev.data;
    if (m.type === "progress") setStatus({ text: m.text, step: m.step, steps: m.steps });
    else if (m.type === "ready") setStatus({ ready: true });
    else if (m.type === "fatal") {
      setStatus({ error: m.message });
      pending.forEach((p) => p.reject(new Error(m.message)));
      pending.clear();
    } else if (m.type === "res") {
      const p = pending.get(m.id);
      pending.delete(m.id);
      p?.resolve({ status: m.status, text: m.text });
    }
  };
  worker.postMessage({ type: "init", engineUrl: new URL("engine/engine.zip", document.baseURI).href });
  return worker;
}

/** Send one API request to the in-browser engine. Aborting cancels it if it has not started. */
export function browserRequest(url: string, init?: RequestInit): Promise<{ status: number; text: string }> {
  const w = engine();
  if (status.error) return Promise.reject(new Error(status.error));
  const id = ++seq;
  return new Promise((resolve, reject) => {
    const signal = init?.signal;
    if (signal?.aborted) { reject(new DOMException("Aborted", "AbortError")); return; }
    pending.set(id, { resolve, reject });
    signal?.addEventListener("abort", () => {
      if (!pending.has(id)) return;
      pending.delete(id);
      w.postMessage({ type: "cancel", id });
      reject(new DOMException("Aborted", "AbortError"));
    }, { once: true });
    w.postMessage({ type: "req", id, method: (init?.method ?? "GET").toUpperCase(), path: url, body: typeof init?.body === "string" ? init.body : "" });
  });
}

export function useEngineStatus() {
  const [s, set] = useState(status);
  useEffect(() => { listeners.add(set); set(status); return () => { listeners.delete(set); }; }, []);
  return s;
}
