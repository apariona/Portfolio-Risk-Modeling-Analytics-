import { browserRequest, IN_BROWSER } from "./engine/client";
import { useEffect, useRef, useState } from "react";

export type Kind = "observed" | "hypothetical";
export type Generator = "gaussian" | "student_t" | "bootstrap";

export interface Holding { label: string; name: string; weight: number }
export interface PortfolioMeta { key: string; name: string; role: string; description: string; allocation: Holding[] }
export interface Meta {
  data_end: string; evidence_period: [string, string];
  data_mode: "real" | "synthetic"; data_notice: string; default_portfolio: string;
  protocol: { version: string; status: string };
  portfolios: PortfolioMeta[];
  industries: { label: string; name: string; group?: string | null }[];
  generators: Record<Generator, string>;
  regimes: string[]; default_regime: string;
  models: Record<string, { label: string; description: string }>;
  verification: string;
  saved_scenarios: Record<string, { label: string; generator: Generator; vol_multiplier: number; corr_stress: number }>;
}

export interface ConditionRow {
  condition: string; model: string; days: number; breaches: number; expected: number;
  ratio: number; ratio_lower: number; ratio_upper: number; judged: boolean; quantile_loss_bp: number;
}
export interface Findings { headline: string; standfirst: string }
export interface Anatomy {
  base_breaches: number; removed_by_volatility: number; removed_only_by_correlation: number;
  not_removed: number; not_removed_but_fhs_holds: number; correlation_alone_removes: number;
}
export interface Interval { value: number | null; lower: number | null; upper: number | null }

export interface Overview {
  portfolio: { key: string; name: string }; allocation: Holding[];
  observed: { kind: "observed"; period: [string, string]; days: number; findings: Findings; by_condition: ConditionRow[];
    totals: Record<string, { breaches: number; expected: number }>; anatomy: Anatomy };
  saved_scenario: { kind: "hypothetical"; label: string; settings: ScenarioRequest & { paths: number; seed: number };
    calibrated: Interval; stressed: Interval };
}

export interface ScorecardRow { model: string; days: number; breaches: number; expected: number; ratio: number;
  p_uc: number; p_ind: number; quantile_loss_bp: number }
export interface Hypothesis { id: string; statement: string; estimate: number; lower: number; upper: number; interval: string; outcome: string }
export interface Reliability {
  kind: "observed"; portfolio: { key: string; name: string }; period: [string, string]; days: number;
  var99: ScorecardRow[]; es975: Record<string, number | string>[];
  reliability: { vol_state: ConditionRow[]; corr_state: ConditionRow[] };
  anatomy: Anatomy; findings: Findings;
  hypotheses: { available: boolean; reason?: string; block20: Hypothesis[]; block60: Hypothesis[]; source?: string };
}

export interface Diversification {
  kind: "observed"; portfolio: { key: string; name: string }; rolling_window_days: number;
  series: { date: string; mean_pair_correlation: number | null; diversification_ratio: number | null;
    portfolio_vol: number | null; average_standalone_vol: number | null }[];
  contributions: { label: string; name: string; weight: number; standalone_vol: number; risk_contribution: number }[];
  summary: { portfolio_vol: number; weighted_standalone_vol: number; diversification_ratio: number; window_start: string; window_end: string };
}

export interface ScenarioRequest {
  portfolio: string; weights?: Record<string, number> | null; value: number; generator: Generator;
  vol_multiplier: number; corr_stress: number; horizon: number; regime: string;
}
export interface CaseSummary {
  var99: Interval & { coverage: number; coverage_basis: string }; es975: Interval & { method: string };
  over10: { count: number; paths: number; probability: number; lower: number; upper: number };
  median_return: number; worst: number;
}
export interface TailSeries { p: number[]; lower: number[]; upper: number[]; count: number[] }
export interface Scenario {
  kind: "hypothetical"; settings_key: string; portfolio: { key: string; name: string }; allocation: Holding[]; value: number;
  calibration: { start: string; end: string; days: number; regime: string; regularized: boolean; notes: string[] };
  settings: ScenarioRequest & { paths: number; seed: number };
  average_correlation: { calibrated: number | null; stressed: number | null };
  nu: number | null;
  cases: { calibrated: CaseSummary; stressed: CaseSummary };
  histogram: { edges: number[]; calibrated: number[]; stressed: number[]; rule: string;
    beyond: Record<"calibrated" | "stressed", { below: number; above: number }> };
  tail: { loss: number[]; band: string; unstable_below_count: number; calibrated: TailSeries; stressed: TailSeries };
  reference: { loss: number; calibrated: { count: number; paths: number; probability: number };
    stressed: { count: number; paths: number; probability: number } };
  uncertainty: string;
}
export interface GeneratorStrip { kind: "hypothetical"; settings_key: string;
  rows: { generator: Generator; label: string; calibrated: number | null; stressed: number | null; refusals?: string[] }[] }

export class ApiError extends Error {
  constructor(message: string, public status: number, public setting?: string) { super(message); }
}

/** One request to the API: the Python server, or in the GitHub Pages build the same Python engine running in
 *  the browser (engine/client.ts). Both return the same status codes and JSON. */
async function transport(url: string, init?: RequestInit): Promise<{ ok: boolean; status: number; json: () => Promise<unknown> }> {
  if (IN_BROWSER) {
    const r = await browserRequest(url, init);
    return { ok: r.status >= 200 && r.status < 300, status: r.status, json: async () => JSON.parse(r.text) };
  }
  return fetch(url, { ...init, headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) } });
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await transport(url, init);
  if (!res.ok) {
    let message = `Request failed (${res.status}).`, setting: string | undefined;
    try {
      const body = (await res.json()) as { code?: string; message?: string; setting?: string | null; detail?: unknown };
      if (body?.code === "refused") { message = body.message ?? message; setting = body.setting ?? undefined; }
      else if (Array.isArray(body?.detail)) message = body.detail.map((d: { msg: string }) => d.msg).join("; ");
    } catch { /* keep the generic message */ }
    throw new ApiError(message, res.status, setting);
  }
  return res.json() as Promise<T>;
}

export function useGet<T>(url: string | null) {
  const [state, setState] = useState<{ data?: T; error?: ApiError; loading: boolean }>({ loading: !!url });
  useEffect(() => {
    if (!url) return;
    const ctrl = new AbortController();
    setState((s) => ({ data: s.data, loading: true }));
    request<T>(url, { signal: ctrl.signal })
      .then((data) => setState({ data, loading: false }))
      .catch((e) => { if (!ctrl.signal.aborted) setState({ error: e instanceof ApiError ? e : new ApiError(String(e), 0), loading: false }); });
    return () => ctrl.abort();
  }, [url]);
  return state;
}

export interface PortfolioBody { portfolio: string; weights: Record<string, number> | null; value?: number }

/** POST with debounce, abort and supersession; keeps the last good data on screen while loading. */
export function usePost<T>(path: string, req: PortfolioBody | null, delay = 120) {
  const [state, setState] = useState<{ data?: T; error?: ApiError; loading: boolean; key?: string }>({ loading: !!req });
  const latest = useRef(0);
  const body = req ? JSON.stringify(req) : null;
  useEffect(() => {
    if (!body) return;
    const id = ++latest.current;
    const ctrl = new AbortController();
    setState((s) => ({ ...s, loading: true }));
    const timer = window.setTimeout(() => {
      request<T>(path, { method: "POST", body, signal: ctrl.signal })
        .then((data) => { if (id === latest.current) setState({ data, loading: false, key: body }); })
        .catch((e) => {
          if (ctrl.signal.aborted || id !== latest.current) return;
          setState((s) => ({ data: s.data, key: s.key, error: e instanceof ApiError ? e : new ApiError(String(e), 0), loading: false }));
        });
    }, delay);
    return () => { window.clearTimeout(timer); ctrl.abort(); };
  }, [path, body, delay]);
  /** current: the data on screen was computed for exactly the active request (never a stale or refused one). */
  return { ...state, current: !!state.data && !!body && state.key === body && !state.error };
}

export const sameSettings = (req: ScenarioRequest, echoed: ScenarioRequest) =>
  (Object.keys(req) as (keyof ScenarioRequest)[]).every((k) => JSON.stringify(req[k] ?? null) === JSON.stringify(echoed[k] ?? null));

/** Live scenario results (DESIGN_SPEC §8): 250 ms debounce, in-flight requests aborted, and any response whose
 *  echoed settings differ from the latest request discarded. The last good result stays on screen while loading. */
export function useLive<T extends { settings_key: string }>(path: string, req: ScenarioRequest, delay = 250) {
  const [state, setState] = useState<{ data?: T; error?: ApiError; loading: boolean }>({ loading: true });
  const latest = useRef(0);
  const body = JSON.stringify(req);
  useEffect(() => {
    const id = ++latest.current;
    const ctrl = new AbortController();
    setState((s) => ({ ...s, loading: true }));
    const timer = window.setTimeout(() => {
      request<T & { settings?: ScenarioRequest }>(path, { method: "POST", body, signal: ctrl.signal })
        .then((data) => {
          if (id !== latest.current) return;                                   // superseded
          if (data.settings && !sameSettings(JSON.parse(body), data.settings)) return;   // stale echo
          setState({ data, loading: false });
        })
        .catch((e) => {
          if (ctrl.signal.aborted || id !== latest.current) return;
          setState((s) => ({ data: s.data, error: e instanceof ApiError ? e : new ApiError(String(e), 0), loading: false }));
        });
    }, delay);
    return () => { window.clearTimeout(timer); ctrl.abort(); };
  }, [path, body, delay]);
  /** current: the data on screen echoes exactly the active request's settings and nothing was refused since. */
  const echoed = (state.data as { settings?: ScenarioRequest } | undefined)?.settings;
  const current = !!state.data && !state.loading && !state.error && (!echoed || sameSettings(req, echoed));
  return { ...state, current };
}
