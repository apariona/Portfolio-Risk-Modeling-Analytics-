import { useLayoutEffect, useRef, useState, type ReactNode } from "react";

export function useWidth<T extends HTMLElement>(fallback = 320) {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(fallback);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    setWidth(el.clientWidth || fallback);
    const ro = new ResizeObserver(([e]) => setWidth(Math.max(280, Math.floor(e.contentRect.width))));
    ro.observe(el);
    return () => ro.disconnect();
  }, [fallback]);
  return [ref, width] as const;
}

export const linear = (d0: number, d1: number, r0: number, r1: number) => (v: number) =>
  d1 === d0 ? (r0 + r1) / 2 : r0 + ((v - d0) / (d1 - d0)) * (r1 - r0);

export function Tooltip({ x, y, width, children }: { x: number; y: number; width: number; children: ReactNode }) {
  const left = x > width - 260 ? undefined : x + 14;
  const right = x > width - 260 ? width - x + 14 : undefined;
  return <div className="tooltip" style={{ left, right, top: Math.max(0, y - 10) }}>{children}</div>;
}

/** Hatch for stressed (hypothetical, champagne) marks: a texture, so identity never relies on colour alone. */
export function Hatch({ id, color = "var(--champagne)", opacity = 0.42 }: { id: string; color?: string; opacity?: number }) {
  return (
    <pattern id={id} width={6} height={6} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <line x1={0} y1={0} x2={0} y2={6} stroke={color} strokeWidth={1.5} opacity={opacity} />
    </pattern>
  );
}

export function DataTable({ caption, head, rows }: { caption: string; head: string[]; rows: (string | number)[][] }) {
  return (
    <details className="footnote" style={{ marginTop: 10 }}>
      <summary style={{ cursor: "pointer", minHeight: 32, display: "flex", alignItems: "center" }}>View as table</summary>
      <div className="table-wrap" style={{ maxHeight: 320, overflowY: "auto" }}>
        <table className="data"><caption className="sr-only">{caption}</caption>
          <thead><tr>{head.map((h) => <th key={h} scope="col">{h}</th>)}</tr></thead>
          <tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => j === 0 ? <th key={j} scope="row">{c}</th> : <td key={j}>{c}</td>)}</tr>)}</tbody>
        </table>
      </div>
    </details>
  );
}
