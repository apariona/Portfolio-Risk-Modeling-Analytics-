import { useRef, type ReactNode } from "react";
import type { ApiError } from "../api";

/** Model identity (DESIGN_SPEC §3): bell curve terracotta, filtered historical platinum, historical sage,
 *  EWMA lavender; the two hybrid cells smoke with distinct dashes. */
export const MODEL_STYLE: Record<string, { color: string; dash?: string; short: string }> = {
  "Gaussian": { color: "var(--terracotta)", short: "Bell curve" },
  "V1C0": { color: "var(--smoke)", dash: "4 3", short: "Fast volatility only" },
  "V0C1": { color: "var(--smoke)", dash: "1 3", short: "Fast correlation only" },
  "EWMA Gaussian": { color: "var(--lavender)", short: "Fast bell curve (EWMA)" },
  "Historical": { color: "var(--sage)", short: "Historical" },
  "FHS": { color: "var(--platinum)", short: "Filtered historical" },
};
export const MODEL_ORDER = ["Gaussian", "V1C0", "V0C1", "EWMA Gaussian", "Historical", "FHS"];

export function ModelDot({ model }: { model: string }) {
  const s = MODEL_STYLE[model];
  return (
    <svg width={14} height={10} aria-hidden="true" style={{ flex: "none" }}>
      {s?.dash ? <line x1={0} x2={14} y1={5} y2={5} stroke="var(--stone)" strokeWidth={2} strokeDasharray={s.dash} />
        : <circle cx={7} cy={5} r={4} fill={s?.color ?? "var(--stone)"} />}
    </svg>
  );
}

/** Evidence grammar: ● observed, ◇ hypothetical. Never colour alone. */
export function Kind({ kind, children }: { kind: "observed" | "hypothetical"; children: ReactNode }) {
  return <div className="cap" style={{ color: kind === "observed" ? "var(--stone)" : "var(--stone)" }}>{kind === "observed" ? "● Observed" : "◇ Hypothetical"} · {children}</div>;
}

export function Status({ loading, error, stale }: { loading?: boolean; error?: ApiError; stale?: boolean }) {
  if (error) return <div className="status err" role="alert"><span aria-hidden="true">⚠</span>{error.message}{stale ? " Showing the last valid result." : ""}</div>;
  return <div className="status" aria-live="polite">{loading ? <><span className="pulse" />Updating…</> : <>&nbsp;</>}</div>;
}

/** Explicit label whenever figures on screen do not belong to the active settings (updating or refused). */
export function StaleNote({ stale, loading, error, what = "settings" }: { stale: boolean; loading?: boolean; error?: { message: string }; what?: string }) {
  if (!stale) return null;
  return (
    <div className="stale" role="status">
      <span aria-hidden="true">{error ? "⚠" : "◌"}</span>
      <span>{error ? <>Refused: {error.message} The figures shown belong to your previous {what}, not the current one.</>
        : loading ? <>Updating. The figures shown still belong to your previous {what}.</>
        : <>The figures shown belong to your previous {what}.</>}</span>
    </div>
  );
}

export function Panel({ title, aside, children, className = "" }: { title?: ReactNode; aside?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`panel ${className}`}>
      {(title || aside) && <div className="panel-h">{typeof title === "string" ? <h2>{title}</h2> : title}{aside}</div>}
      {children}
    </section>
  );
}

export function Info({ onClick, label = "How it’s measured" }: { onClick: () => void; label?: string }) {
  return <button className="linkish" onClick={onClick} style={{ fontSize: 12, color: "var(--ash)" }} aria-label={label}>ⓘ {label}</button>;
}

/** Plain-language definitions, shown on hover or focus: lowering the barrier without leaving the screen. */
export const TERMS: Record<string, string> = {
  var: "Value at Risk (99%): a loss that should be exceeded on only 1 day (or path) in 100.",
  es: "Expected Shortfall (97.5%): the average loss on the worst 2.5% of outcomes, i.e. how bad it gets once past the limit.",
  break: "A break is a day when the actual loss was larger than the model’s 99% limit. A well-built limit breaks about 1 day in 100.",
  corr: "Correlation: how closely two holdings move together, from −1 (opposite) to 1 (in lockstep). This is the average over every pair.",
  dr: "Diversification ratio: the holdings’ own volatility, weighted, divided by the portfolio’s. 1 means no benefit from mixing; higher means more.",
  vol: "Volatility: the typical size of daily moves, scaled to a year. 20% means a one-year move of about ±20% is ordinary.",
  stress: "Stress scales every holding’s volatility and pulls every correlation toward 1, the way markets behave in a panic.",
  risk: "Risk share: how much of the portfolio’s volatility comes from each holding. It can be far larger or smaller than its share of the money.",
};

export function Term({ t, children }: { t: keyof typeof TERMS; children: ReactNode }) {
  return (
    <span className="term" tabIndex={0}>
      {children}
      <span className="term-pop" role="tooltip">{TERMS[t]}</span>
    </span>
  );
}

/** The change since the last distinct value: lets every number say what the user's last move did. */
/** Change since the previous completed result. Pass ready=false while the figure is updating, refused or stale,
 *  so a marker only ever compares two results that were each computed for the settings shown at the time. */
export function useDelta(value: number | null | undefined, ready = true) {
  const ref = useRef<{ cur: number | null; prev: number | null }>({ cur: null, prev: null });
  if (ready && value != null && isFinite(value) && value !== ref.current.cur) {
    ref.current = { prev: ref.current.cur, cur: value };
  }
  const { cur, prev } = ref.current;
  return cur != null && prev != null ? cur - prev : null;
}
