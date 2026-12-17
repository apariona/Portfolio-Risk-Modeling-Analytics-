import { useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import { moneyShort, money, niceTicks, prob, int } from "../format";
import { Hatch, linear, useWidth } from "./common";

/** One distribution of simulated losses, in fractions of portfolio value (positive = loss). */
export interface DistLayer {
  id: string; label: string; kind: "calibrated" | "stressed" | "pin";
  edges: number[]; counts: number[]; above: number; below: number; dash?: string;
}
export interface RefLine { x: number; label: string; color: string }

/** The API reports profit and loss in dollars (losses negative). Charts here read losses as positive fractions of
 *  value, so flip the axis: reverse edges and counts, and the P&L tail below the range becomes the loss tail above it. */
export function toLoss(pnlEdges: number[], counts: number[], beyond: { below: number; above: number }, value: number) {
  return { edges: pnlEdges.map((e) => -e / value).reverse(), counts: [...counts].reverse(), above: beyond.below, below: beyond.above };
}

/** How a histogram reading relates to the requested loss x:
 *  exact   - x is a bin edge of this histogram: an exact count of paths losing more than x;
 *  snapped - x falls inside a bin: the count is exact for the next edge up (`edge`), so it only approximates x;
 *  atMost  - x lies beyond the histogram's range: only an upper bound (paths beyond the top edge) is known;
 *  atLeast - x lies below the range: only a lower bound (paths beyond the bottom edge) is known. */
export type ReadMode = "exact" | "snapped" | "atMost" | "atLeast";
export interface Reading { share: number; count: number; total: number; edge: number; mode: ReadMode; inclusive: boolean }

/** Share of paths beyond a loss, counted from the bins with no interpolation.
 *  NumPy P&L bins are [a, b) except the last, [a, b]. Flipped to losses, bins are (L_j, L_j+1], except the first,
 *  [L_0, L_1]. Summing bins from edge i plus the above-range tail therefore counts paths with a loss strictly
 *  greater than L_i (at least L_0 when i = 0), so tied losses at an edge are handled exactly. */
export function shareBeyond(l: DistLayer, x: number): Reading {
  const e = l.edges, n = e.length - 1;
  const total = l.counts.reduce((a, b) => a + b, 0) + l.above + l.below;
  const tol = 1e-9 * Math.max(1e-6, Math.abs(e[n] - e[0]));
  const out = (count: number, edge: number, mode: ReadMode, inclusive: boolean): Reading =>
    ({ share: total ? count / total : 0, count, total, edge, mode, inclusive });
  if (x > e[n] + tol) return out(l.above, e[n], "atMost", false);
  const sumFrom = (i: number) => l.above + l.counts.slice(i).reduce((a, b) => a + b, 0);
  if (x < e[0] - tol) return out(sumFrom(0), e[0], "atLeast", true);
  const i = e.findIndex((v) => v >= x - tol);
  return out(sumFrom(i), e[i], Math.abs(e[i] - x) <= tol ? "exact" : "snapped", i === 0);
}

export const MODE_PREFIX: Record<ReadMode, string> = { exact: "", snapped: "≈ ", atMost: "≤ ", atLeast: "≥ " };

/** "Losses greater than $X" (or "of $X or more" at the closed bottom edge); gains read as "worse than a $X gain". */
export function lossPhrase(edge: number, inclusive: boolean, value: number) {
  if (edge >= 0) return inclusive ? `Losses of ${money(edge * value)} or more` : `Losses greater than ${money(edge * value)}`;
  return inclusive ? `Anything at or worse than a ${money(-edge * value)} gain` : `Anything worse than a ${money(-edge * value)} gain`;
}

const M = { l: 10, r: 14, t: 34, b: 28 };

export function Distribution({ layers, value, threshold, onThreshold, cursor, onCursor, refs, height = 300, label }: {
  layers: DistLayer[]; value: number; threshold: number | null; onThreshold: (x: number | null) => void;
  cursor: number | null; onCursor: (x: number | null) => void; refs: RefLine[]; height?: number; label: string;
}) {
  const [ref, width] = useWidth<HTMLDivElement>(720);
  const dragging = useRef(false);
  const [focused, setFocused] = useState(false);
  const main = layers.filter((l) => l.kind !== "pin");
  const lead = main.find((l) => l.kind === "stressed") ?? main[0];

  const geo = useMemo(() => {
    const lo = Math.min(...main.map((l) => l.edges[0])), hi = Math.max(...main.map((l) => l.edges[l.edges.length - 1]));
    const dens = (l: DistLayer) => {
      const total = l.counts.reduce((a, b) => a + b, 0) + l.above + l.below || 1;
      return l.counts.map((c, j) => c / total / Math.max(1e-12, l.edges[j + 1] - l.edges[j]));
    };
    const all = layers.map((l) => ({ l, d: dens(l) }));
    const ymax = Math.max(...all.map(({ l, d }) => Math.max(...d.filter((_, j) => l.edges[j + 1] >= lo && l.edges[j] <= hi)))) * 1.08;
    const x = linear(lo, hi, M.l, width - M.r), y = linear(0, ymax, height - M.b, M.t);
    const clampX = (v: number) => Math.max(M.l, Math.min(width - M.r, x(v)));
    const paths = all.map(({ l, d }) => {
      let p = `M${clampX(l.edges[0]).toFixed(1)} ${y(0).toFixed(1)}`;
      d.forEach((v, j) => {
        if (l.edges[j + 1] < lo || l.edges[j] > hi) return;
        p += ` L${clampX(l.edges[j]).toFixed(1)} ${y(v).toFixed(1)} L${clampX(l.edges[j + 1]).toFixed(1)} ${y(v).toFixed(1)}`;
      });
      p += ` L${clampX(l.edges[l.edges.length - 1]).toFixed(1)} ${y(0).toFixed(1)} Z`;
      const peak = d.indexOf(Math.max(...d));
      return { l, p, peakX: clampX((l.edges[peak] + l.edges[peak + 1]) / 2), peakY: y(d[peak]) };
    });
    const inv = (px: number) => lo + ((px - M.l) / (width - M.l - M.r)) * (hi - lo);
    return { lo, hi, x, y, paths, inv, ticks: niceTicks(lo, hi, Math.max(3, Math.floor(width / 120))) };
  }, [layers, width, height]); // eslint-disable-line react-hooks/exhaustive-deps

  const snap = (v: number) => {
    const e = lead.edges, i = e.findIndex((x) => x >= v);
    return i < 0 ? e[e.length - 1] : e[i];
  };
  const step = (dir: number) => {
    const e = lead.edges, base = threshold ?? cursor ?? refs[0]?.x ?? e[Math.floor(e.length / 2)];
    const i = Math.max(0, Math.min(e.length - 1, e.findIndex((x) => x >= base) + dir));
    return e[i];
  };
  const at = (ev: PointerEvent<HTMLDivElement>) => {
    const r = ev.currentTarget.getBoundingClientRect();
    return snap(geo.inv(ev.clientX - r.left));
  };
  const onKey = (ev: KeyboardEvent) => {
    if (ev.key === "ArrowRight" || ev.key === "ArrowLeft") {
      ev.preventDefault();
      const v = step(ev.key === "ArrowRight" ? 1 : -1);
      if (threshold != null) onThreshold(v); else onCursor(v);
    } else if (ev.key === "Enter" && cursor != null) onThreshold(cursor);
    else if (ev.key === "Escape" || ev.key === "Delete" || ev.key === "Backspace") { onThreshold(null); onCursor(null); }
  };

  const read = cursor ?? (focused ? threshold : null);
  const tipX = read != null ? geo.x(read) : 0;
  const stagger = [...refs].sort((a, b) => a.x - b.x);

  return (
    <div ref={ref} className="chart" tabIndex={0} role="application"
      aria-label={`${label}. Move with the arrow keys to read the share of paths beyond any loss; Enter sets a threshold; Escape clears it.`}
      onFocus={() => setFocused(true)} onBlur={() => { setFocused(false); onCursor(null); }} onKeyDown={onKey}
      onPointerMove={(e) => { const v = at(e); onCursor(v); if (dragging.current) onThreshold(v); }}
      onPointerLeave={() => { if (!dragging.current) onCursor(null); }}
      onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); dragging.current = true; onThreshold(at(e)); }}
      onPointerUp={() => { dragging.current = false; }}
      style={{ cursor: "crosshair" }}>
      <svg width={width} height={height} aria-hidden="true">
        <defs><Hatch id="dist-hatch" /></defs>
        {geo.ticks.filter((t) => geo.x(t) > M.l + 44 && geo.x(t) < width - M.r - 44).map((t) => (
          <g key={t}>
            <line x1={geo.x(t)} x2={geo.x(t)} y1={M.t - 6} y2={height - M.b} stroke="var(--hairline)" strokeDasharray={t === 0 ? undefined : "2 4"} />
            <text x={geo.x(t)} y={height - 8} textAnchor="middle">{t === 0 ? "0" : moneyShort(Math.abs(t) * value)}</text>
          </g>
        ))}
        {geo.lo < 0 && <text x={M.l} y={height - 8} textAnchor="start" style={{ fill: "var(--stone)" }}>← gain</text>}
        <text x={width - M.r} y={height - 8} textAnchor="end" style={{ fill: "var(--stone)" }}>loss →</text>
        {threshold != null && <rect x={geo.x(threshold)} y={M.t - 6} width={Math.max(0, width - M.r - geo.x(threshold))} height={height - M.b - M.t + 6} fill="var(--stone)" opacity={0.06} />}
        {geo.paths.map(({ l, p }) => l.kind === "stressed"
          ? <g key={l.id}><path d={p} fill="url(#dist-hatch)" /><path d={p} fill="none" stroke="var(--champagne)" strokeWidth={1.75} /></g>
          : l.kind === "calibrated"
            ? <path key={l.id} d={p} fill="var(--ivory)" fillOpacity={0.05} stroke="var(--ivory)" strokeWidth={1.5} />
            : <path key={l.id} d={p} fill="none" stroke="var(--champagne)" strokeOpacity={0.75} strokeWidth={1.25} strokeDasharray={l.dash} />)}
        {geo.paths.filter(({ l }) => l.kind === "pin").map(({ l, peakX, peakY }) => (
          <text key={`t-${l.id}`} x={peakX} y={peakY - 6} textAnchor="middle" style={{ fill: "var(--champagne)" }}>{l.label}</text>
        ))}
        {stagger.map((r, i) => (
          <g key={r.label}>
            <line x1={geo.x(r.x)} x2={geo.x(r.x)} y1={M.t - 4 + i * 14} y2={height - M.b} stroke={r.color} strokeDasharray="3 4" />
            <text x={geo.x(r.x) + (geo.x(r.x) > width * 0.6 ? -6 : 6)} y={M.t + 6 + i * 14} textAnchor={geo.x(r.x) > width * 0.6 ? "end" : "start"} style={{ fill: r.color }}>{r.label}</text>
          </g>
        ))}
        {threshold != null && (
          <g>
            <line x1={geo.x(threshold)} x2={geo.x(threshold)} y1={8} y2={height - M.b} stroke="var(--stone)" strokeWidth={1.5} />
            <circle cx={geo.x(threshold)} cy={8} r={5} fill="var(--ink)" stroke="var(--stone)" strokeWidth={1.5} />
          </g>
        )}
        {read != null && <line x1={tipX} x2={tipX} y1={M.t - 6} y2={height - M.b} stroke="var(--ash)" strokeWidth={1} />}
      </svg>
      {read != null && (
        <div className="tooltip" style={tipX > width - 300 ? { right: width - tipX + 12, top: 40 } : { left: tipX + 12, top: 40 }}>
          {(() => {
            const head = shareBeyond(lead, read);
            const reads = layers.map((l) => ({ l, s: shareBeyond(l, read) }));
            const approx = reads.some(({ s }) => s.mode !== "exact" || s.edge !== head.edge);
            return (
              <>
                <div className="head">{lossPhrase(head.edge, head.inclusive, value)}</div>
                {reads.map(({ l, s }) => {
                  const shifted = s.mode === "exact" && s.edge !== head.edge;
                  return (
                    <div className="row" key={l.id}>
                      <span>{l.label}{(s.mode !== "exact" || shifted) && <span className="ash"> at {money(s.edge * value)}</span>}</span>
                      <span className="num">{shifted ? "≈ " : MODE_PREFIX[s.mode]}{prob(s.share)}<span className="ash"> · {int(s.count)}</span></span>
                    </div>
                  );
                })}
                <div className="ash" style={{ marginTop: 6 }}>Exact counts of 10,000 simulated paths at each histogram’s own bin edge.{approx ? " ≈ ≤ ≥ mark readings taken at a different edge, or bounds outside a histogram’s range." : ""} Click or press Enter to keep this line.</div>
              </>
            );
          })()}
        </div>
      )}
    </div>
  );
}
