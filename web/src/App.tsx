import { IN_BROWSER, useEngineStatus } from "./engine/client";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useGet, type Meta } from "./api";
import { StoreProvider, useStore } from "./store";
import { Logo } from "./components/Logo";
import { Method } from "./components/Method";
import { Desk } from "./views/Desk";
import { StressLab } from "./views/StressLab";
import { Models } from "./views/Models";
import { Correlation } from "./views/Correlation";
import { Builder } from "./views/Builder";
import { MODEL_ORDER, MODEL_STYLE } from "./components/ui";

const ROUTES = [
  { id: "desk", label: "Desk", key: "1" },
  { id: "build", label: "Build", key: "2" },
  { id: "stress", label: "Stress Lab", key: "3" },
  { id: "models", label: "Model Lineup", key: "4" },
  { id: "correlation", label: "Correlation", key: "5" },
] as const;
type Route = (typeof ROUTES)[number]["id"];
const routeFromHash = (): Route => {
  const h = window.location.hash.replace(/^#\/?/, "");
  return (ROUTES.find((r) => r.id === h)?.id ?? "desk") as Route;
};

export default function App() {
  const meta = useGet<Meta>("/api/meta");
  if (meta.error) return <div className="ws"><p className="status err" role="alert">⚠ The analysis service is not reachable: {meta.error.message}</p></div>;
  if (!meta.data) return IN_BROWSER ? <EngineLoading /> : <div className="ws"><p className="status"><span className="pulse" /> Opening the desk…</p></div>;
  return <StoreProvider meta={meta.data}><Shell /></StoreProvider>;
}

/** First visit to the GitHub Pages build: the Python engine downloads once (then the browser caches it). */
function EngineLoading() {
  const s = useEngineStatus();
  return (
    <main className="ws boot" id="main">
      <div className="boot-card">
        <div className="cap">Black Swan · portfolio risk lab</div>
        <h1 className="title">Starting the risk engine in your browser</h1>
        <p className="lede">Every calculation runs here, on your own computer, using the same Python engine as the research. The first visit downloads about 15 MB; later visits start in seconds.</p>
        {s.error ? (
          <p className="status err" role="alert">⚠ The engine could not start: {s.error} Try reloading the page, or a current version of Chrome, Edge, Firefox or Safari.</p>
        ) : (
          <>
            <div className="boot-bar" role="progressbar" aria-valuemin={0} aria-valuemax={s.steps} aria-valuenow={s.step} aria-label="Starting the engine">
              <span style={{ width: `${(Math.max(s.step, 0.4) / s.steps) * 100}%` }} />
            </div>
            <p className="status" aria-live="polite"><span className="pulse" /> {s.text}…</p>
          </>
        )}
        <p className="hint">Synthetic data: an illustrative market generated with hand-set parameters, not market history.</p>
      </div>
    </main>
  );
}

interface Command { group: string; label: string; hint?: string; run: () => void }

function Palette({ commands, onClose }: { commands: Command[]; onClose: () => void }) {
  const [q, setQ] = useState("");
  const [i, setI] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => { input.current?.focus(); }, []);
  const list = useMemo(() => {
    const words = q.toLowerCase().split(/\s+/).filter(Boolean);
    return commands.filter((c) => words.every((w) => `${c.group} ${c.label} ${c.hint ?? ""}`.toLowerCase().includes(w)));
  }, [q, commands]);
  const run = (c?: Command) => { if (!c) return; onClose(); c.run(); };
  let last = "";
  return (
    <div className="scrim" onMouseDown={onClose}>
      <div className="palette" role="dialog" aria-modal="true" aria-label="Command menu" onMouseDown={(e) => e.stopPropagation()}>
        <input ref={input} value={q} placeholder="Jump to a workspace, portfolio, model or scenario…" aria-label="Search commands"
          aria-controls="cmd-list" aria-activedescendant={list[i] ? `cmd-${i}` : undefined}
          onChange={(e) => { setQ(e.target.value); setI(0); }}
          onKeyDown={(e) => {
            if (e.key === "ArrowDown") { e.preventDefault(); setI((i + 1) % Math.max(1, list.length)); }
            else if (e.key === "ArrowUp") { e.preventDefault(); setI((i - 1 + list.length) % Math.max(1, list.length)); }
            else if (e.key === "Enter") run(list[i]);
            else if (e.key === "Escape") onClose();
          }} />
        <ul id="cmd-list" role="listbox">
          {list.length === 0 && <li className="grp" style={{ textTransform: "none", letterSpacing: 0 }}>Nothing matches.</li>}
          {list.map((c, k) => {
            const head = c.group !== last ? (last = c.group) : null;
            return (
              <li key={`${c.group}-${c.label}`}>
                {head && <div className="grp">{head}</div>}
                <button id={`cmd-${k}`} role="option" aria-selected={k === i} onMouseEnter={() => setI(k)} onClick={() => run(c)}>
                  <span>{c.label}</span>{c.hint && <span className="ash" style={{ fontSize: 12 }}>{c.hint}</span>}
                </button>
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}

function ValueInput() {
  const { state, set } = useStore();
  const [text, setText] = useState(state.value.toLocaleString("en-US"));
  useEffect(() => { setText(state.value.toLocaleString("en-US")); }, [state.value]);
  const commit = () => {
    const raw = text.trim().toLowerCase().replace(/[$,\s]/g, "");
    const m = raw.match(/^(\d+(?:\.\d+)?)([kmb]?)$/);
    const v = m ? parseFloat(m[1]) * ({ "": 1, k: 1e3, m: 1e6, b: 1e9 } as Record<string, number>)[m[2]] : NaN;
    if (v > 0 && v <= 1e12) set({ value: Math.round(v) }); else setText(state.value.toLocaleString("en-US"));
  };
  return (
    <label className="field">Value
      <input className="input num" value={text} inputMode="decimal" aria-label="Portfolio value in dollars (accepts 250k, 2m)"
        onChange={(e) => setText(e.target.value)} onBlur={commit} onKeyDown={(e) => e.key === "Enter" && (e.target as HTMLInputElement).blur()} />
    </label>
  );
}

function Shell() {
  const { state, meta, set, setStress, reset, openPin } = useStore();
  const [route, setRoute] = useState<Route>(routeFromHash);
  const [palette, setPalette] = useState(false);
  const [method, setMethod] = useState(false);
  const go = useCallback((r: string) => {
    window.location.hash = `/${r}`;
    window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
  }, []);
  useEffect(() => {
    const on = () => setRoute(routeFromHash());
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  useEffect(() => {
    document.title = `${ROUTES.find((r) => r.id === route)?.label} · Black Swan`;
  }, [route]);
  useEffect(() => {
    const on = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      const typing = /INPUT|SELECT|TEXTAREA/.test(el.tagName);
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); setPalette((p) => !p); return; }
      if (typing || e.metaKey || e.ctrlKey || e.altKey || palette || method) return;
      if (e.key === "/") { e.preventDefault(); setPalette(true); return; }
      const r = ROUTES.find((x) => x.key === e.key);
      if (r) go(r.id);
      if (e.key === "?") setMethod(true);
    };
    window.addEventListener("keydown", on);
    return () => window.removeEventListener("keydown", on);
  }, [go, palette, method]);

  const commands: Command[] = useMemo(() => [
    ...ROUTES.map((r) => ({ group: "Go to", label: r.label, hint: r.key, run: () => go(r.id) })),
    { group: "Portfolio", label: "Build your own portfolio", hint: "2", run: () => go("build") },
    ...meta.portfolios.map((p) => ({ group: "Portfolio", label: p.name, hint: p.key === state.portfolio ? "current" : `${p.allocation.length} holdings`, run: () => set({ portfolio: p.key }) })),
    ...MODEL_ORDER.map((m) => ({ group: "Follow a model", label: MODEL_STYLE[m].short, hint: m === state.model ? "selected" : undefined, run: () => { set({ model: m }); go("models"); } })),
    ...Object.values(meta.saved_scenarios).map((s) => ({ group: "Stress scenario", label: s.label, hint: `×${s.vol_multiplier} · ${Math.round(s.corr_stress * 100)}%`,
      run: () => { setStress({ generator: s.generator, vol_multiplier: s.vol_multiplier, corr_stress: s.corr_stress }); go("stress"); } })),
    ...state.pins.map((p) => ({ group: "Kept scenario", label: `${p.letter} · ${p.portfolioName}`, hint: `×${p.settings.vol_multiplier} · ${Math.round(p.settings.corr_stress * 100)}%`,
      run: () => { openPin(p); go("stress"); } })),
    { group: "Workspace", label: "How it’s measured", hint: "?", run: () => setMethod(true) },
    { group: "Workspace", label: "Start fresh (clear kept scenarios and selections)", run: () => { reset(); go("desk"); } },
  ], [meta, state.portfolio, state.model, state.pins, go, set, setStress, reset]);

  return (
    <>
      <a href="#main" className="sr-only">Skip to content</a>
      <header className="topbar">
        <a className="brand" href="#/desk" aria-label="Black Swan, Desk"><Logo size={22} /><span>BLACK SWAN</span></a>
        <nav className="tabs" aria-label="Workspaces">
          {ROUTES.map((r) => <a key={r.id} className="tab" href={`#/${r.id}`} aria-current={route === r.id ? "page" : undefined}>{r.label}</a>)}
        </nav>
        <span className="spacer" />
        <button className="jump" onClick={() => setPalette(true)} aria-label="Open command menu"><span className="long">Jump to…</span><kbd>Ctrl K</kbd></button>
        <label className="field"><span className="sr-only">Portfolio</span>
          <select className="select" value={state.portfolio} onChange={(e) => set({ portfolio: e.target.value })} aria-label="Portfolio">
            {Object.keys(state.custom).length > 0 && <option value="custom">Your portfolio</option>}
            {meta.portfolios.map((p) => <option key={p.key} value={p.key}>{p.name}</option>)}
          </select>
        </label>
        <ValueInput />
      </header>
      <div className="band" role="note">
        {meta.data_mode === "synthetic" ? <><strong>SYNTHETIC DATA</strong><span>{meta.data_notice}</span></> : <><strong>REAL DATA · LOCAL</strong><span>{meta.data_notice}</span></>}
        <span className="spacer" />
        <span className="ash">● observed history · ◇ hypothetical scenario</span>
      </div>

      {route === "desk" && <Desk go={go} />}
      {route === "build" && <Builder go={go} />}
      {route === "stress" && <StressLab openMethod={() => setMethod(true)} />}
      {route === "models" && <Models openMethod={() => setMethod(true)} go={go} />}
      {route === "correlation" && <Correlation go={go} />}

      <footer className="foot">
        <span>{meta.data_mode === "synthetic" ? "Synthetic data throughout. " : ""}The app serves 1987–2020 only; the 2021–2024 holdout was scored once under the frozen protocol {meta.protocol.version} and is reported in docs/HOLDOUT_RESULTS.md.</span>
        <span style={{ display: "flex", gap: 16 }}>
          <button className="linkish" onClick={() => setMethod(true)}>How it’s measured</button>
          <span>Keys: <kbd>1</kbd>–<kbd>5</kbd> workspaces · <kbd>K</kbd> keep scenario · <kbd>/</kbd> jump</span>
        </span>
      </footer>
      {palette && <Palette commands={commands} onClose={() => setPalette(false)} />}
      {method && <Method meta={meta} onClose={() => setMethod(false)} />}
    </>
  );
}
