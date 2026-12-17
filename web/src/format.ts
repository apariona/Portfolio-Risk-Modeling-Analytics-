const trim = (v: number) => (v >= 10 ? v.toFixed(0) : v.toFixed(1)).replace(/\.0$/, "");

/** Headline money: nearest $100 above $100k, nearest $10 above $1k (each figure shown once, DESIGN_SPEC §9). */
export function money(x: number | null | undefined): string {
  if (x == null || !isFinite(x)) return "—";
  const a = Math.abs(x);
  const step = a >= 100_000 ? 100 : a >= 1_000 ? 10 : 1;
  return (x < 0 ? "−$" : "$") + (Math.round(a / step) * step).toLocaleString("en-US");
}

export function moneyShort(x: number): string {
  const a = Math.abs(x), s = x < 0 ? "−" : "";
  if (a >= 1e9) return `${s}$${trim(a / 1e9)}B`;
  if (a >= 1e6) return `${s}$${trim(a / 1e6)}M`;
  if (a >= 1e3) return `${s}$${trim(a / 1e3)}k`;
  return `${s}$${Math.round(a)}`;
}

export function pct(p: number | null | undefined, digits = 1): string {
  if (p == null || !isFinite(p)) return "—";
  return `${(p * 100).toFixed(digits)}%`;
}

/** Probability with sensible precision for tails: 23.2%, 0.42%, 0.03%. */
export function prob(p: number): string {
  if (p === 0) return "0%";
  if (p >= 0.1) return pct(p, 1);
  if (p >= 0.01) return pct(p, 2);
  return pct(p, p >= 0.001 ? 2 : 3);
}

export const ratio = (r: number) => `${r.toFixed(r >= 10 ? 0 : 2)}×`;
export const int = (n: number) => Math.round(n).toLocaleString("en-US");

export function niceTicks(lo: number, hi: number, n = 5): number[] {
  const span = hi - lo;
  if (!(span > 0)) return [lo];
  const raw = span / n, mag = 10 ** Math.floor(Math.log10(raw)), e = raw / mag;
  const step = (e >= 7.5 ? 10 : e >= 3.5 ? 5 : e >= 1.5 ? 2 : 1) * mag;
  const out: number[] = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-9; v += step) out.push(Math.abs(v) < step * 1e-9 ? 0 : v);
  return out;
}

export const HORIZONS: Record<number, string> = { 1: "1 day", 5: "1 week", 21: "1 month", 63: "1 quarter" };
export const horizonText = (h: number) => (HORIZONS[h] ?? `${h} trading days`);
