import { createContext, useContext, useEffect, useReducer, useRef, useState, type ReactNode } from "react";
import type { Generator, Meta, Scenario } from "./api";
import { toLoss } from "./charts/Distribution";

/** One connected workspace (Nocturne Desk): the portfolio, value, selected model, stress settings, kept scenarios,
 *  the correlation view and the loss threshold follow the user across every screen and across visits.
 *  Stored only in this browser (localStorage), separately for synthetic and real data. */
export type Condition = "vol_state" | "corr_state";
export interface StressSettings { generator: Generator; vol_multiplier: number; corr_stress: number; horizon: number; regime: string }
export interface PinCase { var99: number | null; es975: number | null; over10: number; worst: number }
export interface Pin {
  id: string; letter: string; created: number; portfolio: string; portfolioName: string; settings: StressSettings;
  weights?: Record<string, number> | null;
  /** All money figures are stored as fractions of portfolio value, so a kept scenario rescales with the value. */
  calibrated: PinCase; stressed: PinCase; corr: { calibrated: number | null; stressed: number | null }; beyondCalibratedVar: number;
  hist: { edges: number[]; stressed: number[]; above: number; below: number };
}
export interface State {
  /** Raw points per industry for the custom portfolio (normalised by the engine); empty until built. */
  custom: Record<string, number>;
  portfolio: string; value: number; model: string; condition: Condition; stress: StressSettings; pins: Pin[];
  corrRange: [number, number] | null; corrDate: number | null; threshold: number | null;
}
type Action =
  | { type: "set"; patch: Partial<State> }
  | { type: "stress"; patch: Partial<StressSettings> }
  | { type: "pin"; pin: Pin }
  | { type: "unpin"; id: string }
  | { type: "reset"; state: State };

export const LETTERS = ["A", "B", "C", "D"];
export const MAX_PINS = 4;

function reducer(s: State, a: Action): State {
  switch (a.type) {
    case "set": return { ...s, ...a.patch };
    case "stress": return { ...s, stress: { ...s.stress, ...a.patch } };
    case "pin": return { ...s, pins: [...s.pins, a.pin].slice(-MAX_PINS) };
    case "unpin": return { ...s, pins: s.pins.filter((p) => p.id !== a.id) };
    case "reset": return a.state;
  }
}

export function defaults(meta: Meta): State {
  return {
    custom: {}, portfolio: meta.default_portfolio, value: 1_000_000, model: "Gaussian", condition: "vol_state",
    stress: { generator: "student_t", vol_multiplier: 1.5, corr_stress: 0.5, horizon: 21, regime: meta.default_regime },
    pins: [], corrRange: null, corrDate: null, threshold: null,
  };
}

const KEY = (meta: Meta) => `blackswan.desk.v2.${meta.data_mode}`;   // v2: kept histograms are loss-oriented

function load(meta: Meta): State {
  const base = defaults(meta);
  try {
    const raw = localStorage.getItem(KEY(meta));
    if (!raw) return base;
    const s = { ...base, ...JSON.parse(raw) } as State;
    const labels = new Set(meta.industries.map((i) => i.label));
    s.custom = Object.fromEntries(Object.entries(s.custom ?? {}).filter(([k, v]) => labels.has(k) && v > 0 && isFinite(v)));
    const customOk = Object.keys(s.custom).length > 0;
    if (!(s.portfolio === "custom" ? customOk : meta.portfolios.some((p) => p.key === s.portfolio))) s.portfolio = base.portfolio;
    if (!meta.regimes.includes(s.stress?.regime)) s.stress = { ...base.stress, ...s.stress, regime: base.stress.regime };
    if (!(s.value > 0 && s.value <= 1e12)) s.value = base.value;
    if (!Object.keys(meta.models).includes(s.model)) s.model = base.model;
    s.pins = Array.isArray(s.pins) ? s.pins.filter((p) => p && p.hist && Array.isArray(p.hist.edges)).slice(-MAX_PINS) : [];
    return s;
  } catch { return base; }
}

const Ctx = createContext<{ state: State; dispatch: (a: Action) => void; meta: Meta } | null>(null);

export function StoreProvider({ meta, children }: { meta: Meta; children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, meta, load);
  useEffect(() => {
    try { localStorage.setItem(KEY(meta), JSON.stringify(state)); } catch { /* private mode: keep in memory */ }
  }, [state, meta]);
  return <Ctx.Provider value={{ state, dispatch, meta }}>{children}</Ctx.Provider>;
}

export function useStore() {
  const c = useContext(Ctx);
  if (!c) throw new Error("StoreProvider missing");
  const { state, dispatch, meta } = c;
  return {
    state, meta,
    set: (patch: Partial<State>) => dispatch({ type: "set", patch }),
    setStress: (patch: Partial<StressSettings>) => dispatch({ type: "stress", patch }),
    pin: (p: Pin) => dispatch({ type: "pin", pin: p }),
    unpin: (id: string) => dispatch({ type: "unpin", id }),
    reset: () => dispatch({ type: "reset", state: defaults(meta) }),
    /** Reopen a kept scenario: its portfolio (and custom weights, if any) and its stress settings. */
    openPin: (p: Pin) => {
      dispatch({ type: "set", patch: { portfolio: p.portfolio, ...(p.weights ? { custom: p.weights } : {}) } });
      dispatch({ type: "stress", patch: { ...p.settings } });
    },
    portfolioName: state.portfolio === "custom" ? "Your portfolio" : meta.portfolios.find((p) => p.key === state.portfolio)?.name ?? state.portfolio,
    /** What every request sends: a preset key, or `custom` with its weights. */
    body: { portfolio: state.portfolio, weights: state.portfolio === "custom" ? state.custom : null },
  };
}

export function pinFromScenario(s: Scenario, letter: string, settings: StressSettings, weights: Record<string, number> | null = null): Pin {
  const v = s.value;
  const f = (x: number | null) => (x == null ? null : x / v);
  const c = (k: "calibrated" | "stressed"): PinCase => ({
    var99: f(s.cases[k].var99.value), es975: f(s.cases[k].es975.value),
    over10: s.cases[k].over10.probability, worst: s.cases[k].worst / v,
  });
  return {
    id: `${s.settings_key}-${Date.now()}`, letter, created: Date.now(), portfolio: s.portfolio.key,
    portfolioName: s.portfolio.key === "custom" ? "Your portfolio" : s.portfolio.name, weights,
    settings, calibrated: c("calibrated"), stressed: c("stressed"), corr: s.average_correlation,
    beyondCalibratedVar: s.reference.stressed.probability,
    hist: (() => { const l = toLoss(s.histogram.edges, s.histogram.stressed, s.histogram.beyond.stressed, v);
      return { edges: l.edges, stressed: l.counts, above: l.above, below: l.below }; })(),
  };
}

/** Animate a number toward its target (restrained: 450 ms ease-out; instant under Reduce Motion). */
export function useTween(target: number | null | undefined, ms = 450) {
  const [v, setV] = useState(target ?? null);
  const from = useRef(target ?? null);
  useEffect(() => {
    if (target == null || !isFinite(target)) { setV(target ?? null); from.current = target ?? null; return; }
    const start = from.current;
    if (start == null || window.matchMedia("(prefers-reduced-motion: reduce)").matches) { setV(target); from.current = target; return; }
    const t0 = performance.now();
    let raf = 0;
    const tick = (t: number) => {
      const k = Math.min(1, (t - t0) / ms), e = 1 - (1 - k) ** 3;
      const cur = start + (target - start) * e;
      setV(cur); from.current = cur;
      if (k < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, ms]);
  return v;
}

export function Tween({ value, format }: { value: number | null | undefined; format: (v: number) => string }) {
  const v = useTween(value);
  return <>{v == null || !isFinite(v) ? "—" : format(v)}</>;
}
