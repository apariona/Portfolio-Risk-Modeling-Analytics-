import { useMemo, type PointerEvent } from "react";
import type { TailSeries } from "../api";
import { money, moneyShort, niceTicks, prob } from "../format";
import { linear, useWidth } from "./common";

const M = { l: 48, r: 14, t: 14, b: 28 };
const UNSTABLE = 20;

/** Tail lens: probability of losing more than x (log scale), calibrated in ivory and stressed in champagne, each with
 *  its pointwise 95% sampling band. Points resting on fewer than 20 paths are drawn dashed. Shares the cursor and
 *  threshold of the distribution above it (values in fractions of portfolio value). */
export function Exceedance({ loss, calibrated, stressed, value, cursor, onCursor, threshold, height = 230 }: {
  loss: number[]; calibrated: TailSeries; stressed: TailSeries; value: number;
  cursor: number | null; onCursor: (x: number | null) => void; threshold: number | null; height?: number;
}) {
  const [ref, width] = useWidth<HTMLDivElement>(720);
  const xs = useMemo(() => loss.map((l) => l / value), [loss, value]);
  const geo = useMemo(() => {
    const pmin = 1e-4, lo = xs[0];
    // End the axis just past the last threshold any simulated path reaches, so the tails fill the width.
    let last = 0;
    xs.forEach((_, i) => { if (stressed.p[i] > 0 || calibrated.p[i] > 0) last = i; });
    const hi = xs[Math.min(xs.length - 1, last + Math.max(2, Math.round(last * 0.08)))];
    const x = linear(lo, hi, M.l, width - M.r);
    const ly = linear(Math.log10(pmin), 0, height - M.b, M.t);
    const y = (p: number) => ly(Math.log10(Math.max(pmin, p)));
    const line = (s: TailSeries, stable: boolean) => {
      let d = "", on = false;
      xs.forEach((v, i) => {
        const ok = (s.count[i] >= UNSTABLE) === stable && s.p[i] > 0;
        if (ok) { d += `${on ? "L" : "M"}${x(v).toFixed(1)} ${y(s.p[i]).toFixed(1)} `; on = true; } else on = false;
      });
      return d;
    };
    const band = (s: TailSeries) => {
      const pts = xs.map((v, i) => [x(v), y(s.upper[i])] as const).filter((_, i) => s.p[i] > 0);
      const low = xs.map((v, i) => [x(v), y(Math.max(1e-4, s.lower[i]))] as const).filter((_, i) => s.p[i] > 0).reverse();
      return pts.length ? `M${[...pts, ...low].map(([a, b]) => `${a.toFixed(1)} ${b.toFixed(1)}`).join(" L")} Z` : "";
    };
    return { x, y, lo, hi, line, band, xt: niceTicks(lo, hi, Math.max(3, Math.floor(width / 120))) };
  }, [xs, width, height, calibrated, stressed]);
  const idx = (v: number) => { let i = xs.findIndex((x) => x >= v); if (i < 0) i = xs.length - 1; return i; };
  const read = cursor != null && cursor >= Math.max(geo.lo, 0) && cursor <= geo.hi ? cursor : null;
  const i = read != null ? idx(read) : -1;
  const move = (e: PointerEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect(), px = e.clientX - r.left;
    onCursor(geo.lo + ((px - M.l) / (width - M.l - M.r)) * (geo.hi - geo.lo));
  };
  const tipX = read != null ? geo.x(read) : 0;
  return (
    <div ref={ref} className="chart" onPointerMove={move} onPointerLeave={() => onCursor(null)} style={{ cursor: "crosshair" }}>
      <svg width={width} height={height} role="img" aria-label="Probability of losing more than each amount, calibrated and stressed, on a logarithmic scale">
        {[1, 0.1, 0.01, 0.001, 0.0001].map((p) => (
          <g key={p}>
            <line x1={M.l} x2={width - M.r} y1={geo.y(p)} y2={geo.y(p)} stroke="var(--hairline)" strokeDasharray={p === 0.01 ? undefined : "2 4"} />
            <text x={M.l - 8} y={geo.y(p) + 4} textAnchor="end">{p >= 0.01 ? `${p * 100}%` : `${p * 100}%`}</text>
          </g>
        ))}
        {geo.xt.map((t) => <text key={t} x={geo.x(t)} y={height - 8} textAnchor="middle">{moneyShort(t * value)}</text>)}
        <path d={geo.band(calibrated)} fill="var(--ivory)" opacity={0.08} />
        <path d={geo.band(stressed)} fill="var(--champagne)" opacity={0.12} />
        <path d={geo.line(calibrated, true)} fill="none" stroke="var(--ivory)" strokeWidth={1.5} />
        <path d={geo.line(calibrated, false)} fill="none" stroke="var(--ivory)" strokeWidth={1} strokeDasharray="2 3" opacity={0.7} />
        <path d={geo.line(stressed, true)} fill="none" stroke="var(--champagne)" strokeWidth={1.75} />
        <path d={geo.line(stressed, false)} fill="none" stroke="var(--champagne)" strokeWidth={1} strokeDasharray="2 3" opacity={0.7} />
        {threshold != null && threshold >= geo.lo && threshold <= geo.hi && <line x1={geo.x(threshold)} x2={geo.x(threshold)} y1={M.t} y2={height - M.b} stroke="var(--stone)" strokeWidth={1.5} />}
        {read != null && (
          <g>
            <line x1={tipX} x2={tipX} y1={M.t} y2={height - M.b} stroke="var(--ash)" />
            {calibrated.p[i] > 0 && <circle cx={tipX} cy={geo.y(calibrated.p[i])} r={3.5} fill="var(--ink)" stroke="var(--ivory)" strokeWidth={1.5} />}
            {stressed.p[i] > 0 && <circle cx={tipX} cy={geo.y(stressed.p[i])} r={3.5} fill="var(--ink)" stroke="var(--champagne)" strokeWidth={1.5} />}
          </g>
        )}
      </svg>
      {read != null && (
        <div className="tooltip" style={tipX > width - 300 ? { right: width - tipX + 12, top: 8 } : { left: tipX + 12, top: 8 }}>
          <div className="head">Losing more than {money(xs[i] * value)}</div>
          <div className="row"><span>◇ As calibrated</span><span className="num">{prob(calibrated.p[i])}</span></div>
          <div className="row"><span>◇ Stressed</span><span className="num">{prob(stressed.p[i])}</span></div>
          <div className="ash" style={{ marginTop: 6 }}>95% sampling band {prob(stressed.lower[i])}–{prob(stressed.upper[i])} (stressed){stressed.count[i] < UNSTABLE ? "; fewer than 20 paths, unstable" : ""}.</div>
        </div>
      )}
    </div>
  );
}
