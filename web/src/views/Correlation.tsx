import { useEffect, useMemo, useRef, useState } from "react";
import { usePost, type Diversification } from "../api";
import { pct } from "../format";
import { useStore } from "../store";
import { TimeStack, type Episode } from "../charts/TimeStack";
import { DataTable } from "../charts/common";
import { Panel, StaleNote, Status } from "../components/ui";

const ANN = Math.sqrt(252);
/** The named calibration windows of the frozen engine (blackswan/montecarlo.REGIMES), shaded on real data only. */
const EPISODES: [string, string, string][] = [
  ["1987 crash", "1987-08-01", "1988-01-31"], ["Dot-com bust", "2000-01-01", "2002-12-31"],
  ["Financial crisis", "2008-09-01", "2009-03-31"], ["Pandemic shock", "2020-02-01", "2020-06-30"],
];
const fmtDate = (t: number) => new Date(t).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
type Field = "mean_pair_correlation" | "diversification_ratio" | "portfolio_vol" | "average_standalone_vol";

/** Descriptive rank of a value within the whole series: the share of windows at or below it. */
function rankOf(values: (number | null)[], v: number) {
  const xs = values.filter((x): x is number => x != null);
  return xs.filter((x) => x <= v).length / xs.length;
}

export function Correlation({ go }: { go: (r: string) => void }) {
  const { state, meta, set, portfolioName, body } = useStore();
  const q = usePost<Diversification>("/api/diversification", body);
  const [cursor, setCursor] = useState<number | null>(null);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const playAt = useRef(0);
  const d = q.data;
  const real = meta.data_mode === "real";

  const s = useMemo(() => {
    if (!d) return null;
    const col = (f: Field, k = 1) => d.series.map((r) => (r[f] == null ? null : (r[f] as number) * k));
    return { dates: d.series.map((r) => Date.parse(r.date)), corr: col("mean_pair_correlation"), dr: col("diversification_ratio"),
      pv: col("portfolio_vol", ANN), sv: col("average_standalone_vol", ANN) };
  }, [d]);
  const episodes: Episode[] = real ? EPISODES.map(([label, a, b]) => ({ label, start: Date.parse(a), end: Date.parse(b) })) : [];

  const nearest = (t: number) => s ? s.dates.reduce((bi, x, i) => (Math.abs(x - t) < Math.abs(s.dates[bi] - t) ? i : bi), 0) : 0;
  const at = cursor ?? (state.corrDate != null ? nearest(state.corrDate) : s ? s.dates.length - 1 : 0);
  const snap = s ? { date: s.dates[at], corr: s.corr[at], dr: s.dr[at], pv: s.pv[at], sv: s.sv[at] } : null;
  const ep = snap ? episodes.find((e) => snap.date >= e.start && snap.date <= e.end) : undefined;
  const extremes = useMemo(() => {
    if (!s) return null;
    let hi = 0, lo = 0;
    s.corr.forEach((v, i) => { if (v != null && v > (s.corr[hi] ?? -1)) hi = i; if (v != null && v < (s.corr[lo] ?? 2)) lo = i; });
    return { hi, lo };
  }, [s]);
  // Playback: walks the cursor through the visible years, then rests on the last window.
  const bounds = () => {
    if (!s) return [0, 0] as const;
    const [a, b] = state.corrRange ?? [s.dates[0], s.dates[s.dates.length - 1]];
    const lo = Math.max(0, s.dates.findIndex((x) => x >= a)), hiI = s.dates.findIndex((x) => x > b);
    return [lo, hiI < 0 ? s.dates.length - 1 : hiI - 1] as const;
  };
  const togglePlay = () => {
    if (!s) return;
    if (playing) { setPlaying(false); if (cursor != null) set({ corrDate: s.dates[cursor] }); setCursor(null); return; }
    const [lo, hi] = bounds();
    const start = state.corrDate != null ? nearest(state.corrDate) : lo;
    playAt.current = start >= hi ? lo : Math.max(lo, start);
    setCursor(playAt.current); setPlaying(true);
  };
  useEffect(() => {
    if (!playing || !s) return;
    const [, hi] = bounds();
    let raf = 0, last = performance.now();
    const tick = (now: number) => {
      playAt.current += ((now - last) / 1000) * 40 * speed; last = now;    // 40 five-day steps ≈ 0.8 years per second at 1×
      const i = Math.min(hi, Math.floor(playAt.current));
      setCursor(i);
      if (i >= hi) { setPlaying(false); set({ corrDate: s.dates[i] }); setCursor(null); return; }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [playing, speed, s, state.corrRange]); // eslint-disable-line react-hooks/exhaustive-deps

  const contributions = d ? [...d.contributions].sort((a, b) => b.risk_contribution - a.risk_contribution) : [];

  return (
    <main className="ws" id="main">
      <div style={{ display: "flex", justifyContent: "space-between", gap: 24, alignItems: "flex-end", flexWrap: "wrap" }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <div className="cap">● Observed · {portfolioName} · rolling {d?.rolling_window_days ?? 63}-day windows{real ? "" : " · synthetic history"}</div>
          <h1 className="title">Correlation</h1>
          <p className="lede">How closely the holdings have moved together, and what that did to the protection diversification gives. Move through time; every panel follows.</p>
        </div>
        <Status loading={q.loading} error={q.error} />
      </div>

      <StaleNote stale={!!d && !q.current} loading={q.loading} error={q.error} what="portfolio" />
      <div className={`corr ${d && !q.current ? "is-stale" : ""}`}>
        <Panel title={<div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
            <button className="btn primary" onClick={togglePlay} disabled={!s} aria-pressed={playing}>{playing ? "❚❚ Pause" : "▶ Play through history"}</button>
            <div className="seg" role="group" aria-label="Playback speed" style={{ minWidth: 150 }}>
              {[1, 3, 8].map((v) => <button key={v} aria-pressed={speed === v} onClick={() => setSpeed(v)}>{v}×</button>)}
            </div>
          </div>} aside={<span className="hint">Every panel, and the snapshot, follows the playhead. Pause to keep the date.</span>}>
          {s ? (
            <TimeStack dates={s.dates} range={state.corrRange} onRange={(r) => set({ corrRange: r })}
              cursor={cursor} onCursor={(i) => { if (!playing) setCursor(i); }} pinned={state.corrDate} onPin={(t) => set({ corrDate: t })} episodes={episodes}
              label="Average correlation, diversification ratio and volatility over time"
              panels={[
                { id: "c", title: "Average correlation between holdings", height: 170, format: (v) => v.toFixed(2),
                  lines: [{ label: "Average correlation", values: s.corr, color: "var(--ivory)", width: 1.5 }] },
                { id: "d", title: "Diversification ratio (standalone risk ÷ portfolio risk)", height: 130, format: (v) => v.toFixed(2),
                  ref: { value: 1, label: "1 = no benefit" }, lines: [{ label: "Diversification ratio", values: s.dr, color: "var(--stone)" }] },
                { id: "v", title: "Volatility, annualised", height: 150, format: (v) => pct(v, 0),
                  lines: [{ label: "Average holding", values: s.sv, color: "var(--smoke)", dash: "4 3" }, { label: "Portfolio", values: s.pv, color: "var(--ivory)" }] },
              ]} />
          ) : <div className="empty" style={{ height: 520 }} />}
          {s && <DataTable caption="Rolling series" head={["Date", "Average correlation", "Diversification ratio", "Portfolio volatility", "Average holding volatility"]}
            rows={s.dates.map((t, i) => [new Date(t).toISOString().slice(0, 10), s.corr[i]?.toFixed(3) ?? "—", s.dr[i]?.toFixed(3) ?? "—", pct(s.pv[i], 1), pct(s.sv[i], 1)])} />}
        </Panel>

        <aside className="sticky">
          {snap && s && (
            <Panel title={playing ? "Playing" : cursor != null ? "Under the cursor" : state.corrDate != null ? "Kept date" : "Latest window"}
              aside={state.corrDate != null && cursor == null ? <button className="linkish" style={{ fontSize: 12 }} onClick={() => set({ corrDate: null })}>clear</button> : undefined}>
              <div className="snap" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                <div style={{ font: "400 28px/1.1 var(--serif)" }}>{fmtDate(snap.date)}</div>
                {ep && <div className="cap">Within {ep.label}</div>}
                {([["Average correlation", snap.corr, (v: number) => v.toFixed(2), s.corr],
                   ["Diversification ratio", snap.dr, (v: number) => v.toFixed(2), s.dr],
                   ["Portfolio volatility", snap.pv, (v: number) => pct(v, 1), s.pv]] as const).map(([label, v, f, all]) => (
                  <div key={label} style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13 }}><span className="stone">{label}</span><span className="num">{v == null ? "—" : f(v)}</span></div>
                    {v != null && (
                      <div style={{ position: "relative", height: 6, background: "var(--raised)", borderRadius: 3 }} aria-hidden="true">
                        <div style={{ position: "absolute", left: `calc(${rankOf(all, v) * 100}% - 1px)`, top: -3, width: 2, height: 12, background: "var(--platinum)", transition: "left .2s" }} />
                      </div>
                    )}
                    {v != null && <span className="hint">At or above {pct(rankOf(all, v), 0)} of all windows in this history</span>}
                  </div>
                ))}
                {snap.sv != null && snap.pv != null && <p className="hint">Diversification cut volatility from {pct(snap.sv, 1)} to {pct(snap.pv, 1)} in this window.</p>}
              </div>
            </Panel>
          )}
          {extremes && s && (
            <Panel title="Jump to">
              <div className="chips">
                <button className="chip" onClick={() => set({ corrDate: s.dates[extremes.hi] })}>Most correlated window</button>
                <button className="chip" onClick={() => set({ corrDate: s.dates[extremes.lo] })}>Least correlated window</button>
                {episodes.map((e) => <button key={e.label} className="chip" onClick={() => set({ corrRange: [e.start - 400 * 864e5, e.end + 400 * 864e5], corrDate: null })}>{e.label}</button>)}
              </div>
              <p className="hint" style={{ marginTop: 10 }}>Want to see what a correlated market does to your losses? <button className="linkish" onClick={() => go("stress")}>Raise correlation stress in the Stress Lab</button>.</p>
            </Panel>
          )}
          {d && (
            <Panel title="Risk share by holding" aside={<span className="hint">{d.summary.window_start} to {d.summary.window_end}</span>}>
              <div className="list-row ash" style={{ borderTop: 0, fontSize: 12 }}><span>Holding</span><span className="num">weight</span><span className="num">risk share</span></div>
              <div style={{ maxHeight: 320, overflowY: "auto" }}>
                {contributions.map((c) => (
                  <div className="list-row" key={c.label}>
                    <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{c.name}</span>
                    <span className="num ash">{pct(c.weight, 1)}</span><span className="num">{pct(c.risk_contribution, 1)}</span>
                  </div>
                ))}
              </div>
            </Panel>
          )}
        </aside>
      </div>
    </main>
  );
}
