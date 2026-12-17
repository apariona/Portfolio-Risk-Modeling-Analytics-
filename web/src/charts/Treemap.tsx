import { useMemo } from "react";
import { pct } from "../format";
import { useWidth } from "./common";

export interface Tile { id: string; label: string; size: number; shade: number; note?: string }
interface Rect { x: number; y: number; w: number; h: number }

/** Squarified treemap (Bruls, Huizing & van Wijk 2000): a layout only, no analytics. */
function squarify(items: { id: string; v: number }[], r: Rect): Map<string, Rect> {
  const out = new Map<string, Rect>();
  const total = items.reduce((a, b) => a + b.v, 0);
  if (!(total > 0)) return out;
  const scale = (r.w * r.h) / total;
  let rest = items.map((i) => ({ id: i.id, a: i.v * scale })).filter((i) => i.a > 0);
  let box = { ...r };
  const worst = (row: { a: number }[], side: number) => {
    const s = row.reduce((a, b) => a + b.a, 0), mx = Math.max(...row.map((x) => x.a)), mn = Math.min(...row.map((x) => x.a));
    return Math.max((side * side * mx) / (s * s), (s * s) / (side * side * mn));
  };
  while (rest.length) {
    const side = Math.min(box.w, box.h);
    let row = [rest[0]], i = 1;
    while (i < rest.length && worst([...row, rest[i]], side) <= worst(row, side)) { row.push(rest[i]); i++; }
    const s = row.reduce((a, b) => a + b.a, 0);
    if (box.w >= box.h) {
      const w = s / box.h; let y = box.y;
      row.forEach((t) => { const h = t.a / w; out.set(t.id, { x: box.x, y, w, h }); y += h; });
      box = { x: box.x + w, y: box.y, w: box.w - w, h: box.h };
    } else {
      const h = s / box.w; let x = box.x;
      row.forEach((t) => { const w = t.a / h; out.set(t.id, { x, y: box.y, w, h }); x += w; });
      box = { x: box.x, y: box.y + h, w: box.w, h: box.h - h };
    }
    rest = rest.slice(row.length);
  }
  return out;
}

/** Composition: tile area = `size`, ivory shade = `shade` (0–1). Tiles glide to new positions as weights change. */
export function Treemap({ tiles, height = 360, focus, onPick, sizeLabel }: {
  tiles: Tile[]; height?: number; focus?: string | null; onPick?: (id: string) => void; sizeLabel: string;
}) {
  const [ref, width] = useWidth<HTMLDivElement>(700);
  const total = tiles.reduce((a, b) => a + b.size, 0);
  const rects = useMemo(() => squarify([...tiles].sort((a, b) => b.size - a.size).map((t) => ({ id: t.id, v: t.size })), { x: 0, y: 0, w: width, h: height }),
    [tiles, width, height]);
  return (
    <div ref={ref} className="treemap" style={{ height }} role="list" aria-label={`Portfolio composition; tile area is ${sizeLabel}`}>
      {tiles.map((t) => {
        const r = rects.get(t.id);
        if (!r) return null;
        const big = r.w > 74 && r.h > 40, share = total ? t.size / total : 0;
        return (
          <button key={t.id} role="listitem" className={`tile ${focus === t.id ? "on" : ""}`}
            style={{ left: r.x, top: r.y, width: Math.max(0, r.w - 2), height: Math.max(0, r.h - 2),
              background: `rgba(239,235,227,${(0.04 + 0.32 * Math.max(0, Math.min(1, t.shade))).toFixed(3)})` }}
            onClick={() => onPick?.(t.id)} title={`${t.label}: ${pct(share, 1)} ${sizeLabel}${t.note ? ` · ${t.note}` : ""}`}
            aria-label={`${t.label}, ${pct(share, 1)} ${sizeLabel}${t.note ? `, ${t.note}` : ""}`}>
            {big && <><span className="tile-name">{t.label}</span><span className="tile-num">{pct(share, 1)}</span></>}
          </button>
        );
      })}
    </div>
  );
}
