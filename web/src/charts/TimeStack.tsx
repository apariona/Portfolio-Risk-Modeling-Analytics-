import { useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import { niceTicks } from "../format";
import { linear, useWidth } from "./common";

export interface TLine { label: string; values: (number | null)[]; color: string; dash?: string; width?: number }
export interface TPanel { id: string; title: string; lines: TLine[]; format: (v: number) => string; height?: number; ref?: { value: number; label: string } }
export interface Episode { start: number; end: number; label: string }

const M = { l: 52, r: 16 };
const fmtDate = (t: number) => new Date(t).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const year = (t: number) => new Date(t).getUTCFullYear();

/** Several time series on one shared, synchronised time axis. Hover or arrow keys move one cursor through every
 *  panel; click keeps a date; drag across the overview strip to zoom, double-click it to see the whole history. */
export function TimeStack({ dates, panels, range, onRange, cursor, onCursor, pinned, onPin, episodes = [], label }: {
  dates: number[]; panels: TPanel[]; range: [number, number] | null; onRange: (r: [number, number] | null) => void;
  cursor: number | null; onCursor: (i: number | null) => void; pinned: number | null; onPin: (t: number | null) => void;
  episodes?: Episode[]; label: string;
}) {
  const [ref, width] = useWidth<HTMLDivElement>(900);
  const [r0, r1] = range ?? [dates[0], dates[dates.length - 1]];
  const x = useMemo(() => linear(r0, r1, M.l, width - M.r), [r0, r1, width]);
  const full = useMemo(() => linear(dates[0], dates[dates.length - 1], M.l, width - M.r), [dates, width]);
  const lo = useMemo(() => Math.max(0, dates.findIndex((d) => d >= r0) - 1), [dates, r0]);
  const hi = useMemo(() => { const i = dates.findIndex((d) => d > r1); return i < 0 ? dates.length - 1 : i; }, [dates, r1]);
  const nearest = (t: number) => {
    let a = 0, b = dates.length - 1;
    while (b - a > 1) { const m = (a + b) >> 1; if (dates[m] < t) a = m; else b = m; }
    return Math.abs(dates[a] - t) <= Math.abs(dates[b] - t) ? a : b;
  };
  const tAt = (px: number, d0 = r0, d1 = r1) => d0 + ((px - M.l) / (width - M.l - M.r)) * (d1 - d0);
  const yearTicks = useMemo(() => {
    const span = year(r1) - year(r0), stepY = span > 24 ? 4 : span > 12 ? 2 : 1, out: number[] = [];
    for (let y = year(r0); y <= year(r1); y++) if ((y % stepY) === 0) { const t = Date.UTC(y, 0, 1); if (t >= r0 && t <= r1) out.push(t); }
    return out;
  }, [r0, r1]);

  const move = (e: PointerEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    onCursor(nearest(tAt(e.clientX - r.left)));
  };
  const onKey = (e: KeyboardEvent) => {
    const cur = cursor ?? (pinned != null ? nearest(pinned) : hi);
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      e.preventDefault();
      const jump = e.shiftKey ? 20 : 1;
      onCursor(Math.max(lo, Math.min(hi, cur + (e.key === "ArrowRight" ? jump : -jump))));
    } else if (e.key === "Enter") onPin(dates[cur]);
    else if (e.key === "Escape") { onPin(null); onCursor(null); }
  };

  // overview brush
  const drag = useRef<number | null>(null);
  const [sel, setSel] = useState<[number, number] | null>(null);
  const brushDown = (e: PointerEvent<SVGSVGElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    const r = e.currentTarget.getBoundingClientRect(), t = tAt(e.clientX - r.left, dates[0], dates[dates.length - 1]);
    drag.current = t; setSel([t, t]);
  };
  const brushMove = (e: PointerEvent<SVGSVGElement>) => {
    if (drag.current == null) return;
    const r = e.currentTarget.getBoundingClientRect(), t = tAt(e.clientX - r.left, dates[0], dates[dates.length - 1]);
    setSel([Math.min(drag.current, t), Math.max(drag.current, t)]);
  };
  const brushUp = () => {
    if (sel && sel[1] - sel[0] > 1000 * 86400 * 90) onRange([Math.max(dates[0], sel[0]), Math.min(dates[dates.length - 1], sel[1])]);
    drag.current = null; setSel(null);
  };

  const ci = cursor != null && cursor >= lo && cursor <= hi ? cursor : null;
  const pin = pinned != null && pinned >= r0 && pinned <= r1 ? pinned : null;
  const first = panels[0];

  return (
    <div ref={ref} style={{ display: "flex", flexDirection: "column", gap: 4 }}>
      <div className="chart" tabIndex={0} role="application" onKeyDown={onKey}
        aria-label={`${label}. Arrow keys move through time (Shift for larger steps); Enter keeps a date; Escape clears.`}
        onPointerMove={move} onPointerLeave={() => onCursor(null)}
        onClick={(e) => { const r = e.currentTarget.getBoundingClientRect(); onPin(dates[Math.max(lo, Math.min(hi, nearest(tAt(e.clientX - r.left))))]); }}
        style={{ cursor: "crosshair" }}>
        {panels.map((p, k) => {
          const h = p.height ?? 150, top = 12, bottom = 6;
          const vals = p.lines.flatMap((l) => l.values.slice(lo, hi + 1).filter((v): v is number => v != null && isFinite(v)));
          let vmin = Math.min(...vals, p.ref?.value ?? Infinity), vmax = Math.max(...vals, p.ref?.value ?? -Infinity);
          const pad = (vmax - vmin) * 0.08 || 0.05; vmin -= pad; vmax += pad;
          const y = linear(vmin, vmax, h - bottom, top);
          const path = (l: TLine) => {
            let d = "", on = false;
            for (let i = lo; i <= hi; i++) {
              const v = l.values[i];
              if (v == null || !isFinite(v)) { on = false; continue; }
              d += `${on ? "L" : "M"}${x(dates[i]).toFixed(1)} ${y(v).toFixed(1)} `; on = true;
            }
            return d;
          };
          return (
            <div key={p.id} style={{ position: "relative" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", padding: `0 ${M.r}px 0 ${M.l}px`, gap: 12 }}>
                <span style={{ fontSize: 12, color: "var(--stone)" }}>{p.title}</span>
                <span className="legend">{p.lines.length > 1 && p.lines.map((l) => (
                  <span key={l.label}><svg width={18} height={8} aria-hidden="true"><line x1={0} x2={18} y1={4} y2={4} stroke={l.color} strokeWidth={2} strokeDasharray={l.dash} /></svg>{l.label}</span>
                ))}</span>
              </div>
              <svg width={width} height={h} aria-hidden="true">
                {episodes.filter((e) => e.end >= r0 && e.start <= r1).map((e) => (
                  <rect key={e.label} x={x(Math.max(e.start, r0))} width={Math.max(2, x(Math.min(e.end, r1)) - x(Math.max(e.start, r0)))} y={top} height={h - top - bottom} fill="var(--stone)" opacity={0.07} />
                ))}
                {niceTicks(vmin, vmax, 3).map((t) => (
                  <g key={t}>
                    <line x1={M.l} x2={width - M.r} y1={y(t)} y2={y(t)} stroke="var(--hairline)" strokeDasharray="2 4" />
                    <text x={M.l - 8} y={y(t) + 4} textAnchor="end">{p.format(t)}</text>
                  </g>
                ))}
                {p.ref && <g><line x1={M.l} x2={width - M.r} y1={y(p.ref.value)} y2={y(p.ref.value)} stroke="var(--ash)" strokeDasharray="4 4" />
                  <text x={M.l + 6} y={y(p.ref.value) - 5}>{p.ref.label}</text></g>}
                {p.lines.map((l) => <path key={l.label} d={path(l)} fill="none" stroke={l.color} strokeWidth={l.width ?? 1.5} strokeDasharray={l.dash} strokeLinejoin="round" />)}
                {pin != null && <line x1={x(pin)} x2={x(pin)} y1={top} y2={h - bottom} stroke="var(--platinum)" strokeWidth={1.5} />}
                {ci != null && (
                  <g>
                    <line x1={x(dates[ci])} x2={x(dates[ci])} y1={top} y2={h - bottom} stroke="var(--ash)" />
                    {p.lines.map((l) => l.values[ci] != null && <circle key={l.label} cx={x(dates[ci])} cy={y(l.values[ci] as number)} r={3.5} fill="var(--ink)" stroke={l.color} strokeWidth={1.5} />)}
                  </g>
                )}
                {k === panels.length - 1 && yearTicks.map((t) => <text key={t} x={x(t)} y={h - 0} textAnchor="middle" dy={0}>{year(t)}</text>)}
              </svg>
              {ci != null && k === 0 && (
                <div className="tooltip" style={{ top: -2, minWidth: 0, padding: "4px 8px", ...(x(dates[ci]) > width - 160 ? { right: width - x(dates[ci]) + 8 } : { left: x(dates[ci]) + 8 }) }}>
                  <span className="num" style={{ color: "var(--ivory)" }}>{fmtDate(dates[ci])}</span>
                </div>
              )}
            </div>
          );
        })}
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: `8px ${M.r}px 0 ${M.l}px`, gap: 12 }}>
        <span className="hint">Drag across the strip to zoom · double-click it for the whole history · click the charts to keep a date</span>
        {range && <button className="btn" onClick={() => onRange(null)}>Show all years</button>}
      </div>
      <svg width={width} height={46} style={{ cursor: "ew-resize", touchAction: "none" }} role="img" aria-label="Overview of the full history; drag to zoom"
        onPointerDown={brushDown} onPointerMove={brushMove} onPointerUp={brushUp} onDoubleClick={() => onRange(null)}>
        <rect x={M.l} y={4} width={width - M.l - M.r} height={34} fill="var(--surface)" stroke="var(--hairline)" rx={4} />
        {first && (() => {
          const l = first.lines[0], vals = l.values.filter((v): v is number => v != null);
          const ymn = Math.min(...vals), ymx = Math.max(...vals), y = linear(ymn, ymx, 34, 8);
          let d = "", on = false;
          l.values.forEach((v, i) => { if (v == null) { on = false; return; } d += `${on ? "L" : "M"}${full(dates[i]).toFixed(1)} ${y(v).toFixed(1)} `; on = true; });
          return <path d={d} fill="none" stroke="var(--smoke)" strokeWidth={1} />;
        })()}
        <rect x={full(r0)} y={4} width={Math.max(2, full(r1) - full(r0))} height={34} fill="var(--platinum)" opacity={range ? 0.12 : 0.05} stroke={range ? "var(--platinum)" : "none"} rx={3} />
        {sel && <rect x={full(sel[0])} y={4} width={Math.max(1, full(sel[1]) - full(sel[0]))} height={34} fill="var(--platinum)" opacity={0.2} />}
        {pinned != null && <line x1={full(pinned)} x2={full(pinned)} y1={4} y2={38} stroke="var(--platinum)" strokeWidth={1.5} />}
      </svg>
    </div>
  );
}
