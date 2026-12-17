import { useMemo, useState } from "react";
import { usePost, useLive, type Diversification, type Overview, type Scenario, type ScenarioRequest } from "../api";
import { horizonText, int, money, pct, prob, ratio } from "../format";
import { Tween, useStore } from "../store";
import { MODEL_ORDER, MODEL_STYLE, ModelDot, Panel, StaleNote, Status, Term } from "../components/ui";
import { Treemap } from "../charts/Treemap";
import { linear, useWidth } from "../charts/common";
import { settingsText } from "./StressLab";

const fmtDate = (t: number) => new Date(t).toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });

function Spark({ dates, values, pinned, onPick }: { dates: number[]; values: (number | null)[]; pinned: number | null; onPick: (t: number) => void }) {
  const [ref, width] = useWidth<HTMLDivElement>(520);
  const [hover, setHover] = useState<number | null>(null);
  const h = 96;
  const vals = values.filter((v): v is number => v != null);
  const x = linear(dates[0], dates[dates.length - 1], 0, width), y = linear(Math.min(...vals), Math.max(...vals), h - 6, 6);
  let d = "", on = false;
  values.forEach((v, i) => { if (v == null) { on = false; return; } d += `${on ? "L" : "M"}${x(dates[i]).toFixed(1)} ${y(v).toFixed(1)} `; on = true; });
  const idx = (px: number) => { const t = dates[0] + (px / width) * (dates[dates.length - 1] - dates[0]); let i = dates.findIndex((q) => q >= t); return i < 0 ? dates.length - 1 : i; };
  const hi = hover ?? null;
  return (
    <div ref={ref} className="chart" style={{ cursor: "pointer" }} onPointerMove={(e) => setHover(idx(e.clientX - e.currentTarget.getBoundingClientRect().left))}
      onPointerLeave={() => setHover(null)} onClick={() => hi != null && onPick(dates[hi])}>
      <svg width={width} height={h} role="img" aria-label="Average correlation between holdings over the full history; click to open that date in Correlation">
        <path d={d} fill="none" stroke="var(--ivory)" strokeWidth={1.25} />
        {pinned != null && <line x1={x(pinned)} x2={x(pinned)} y1={0} y2={h} stroke="var(--platinum)" strokeWidth={1.5} />}
        {hi != null && values[hi] != null && <g><line x1={x(dates[hi])} x2={x(dates[hi])} y1={0} y2={h} stroke="var(--ash)" />
          <circle cx={x(dates[hi])} cy={y(values[hi] as number)} r={3.5} fill="var(--ink)" stroke="var(--ivory)" strokeWidth={1.5} /></g>}
      </svg>
      {hi != null && values[hi] != null && (
        <div className="tooltip" style={{ top: -8, minWidth: 0, ...(x(dates[hi]) > width - 200 ? { right: width - x(dates[hi]) + 10 } : { left: x(dates[hi]) + 10 }) }}>
          <div className="head">{fmtDate(dates[hi])}</div>
          <div className="row"><span>Average correlation</span><span className="num">{(values[hi] as number).toFixed(2)}</span></div>
          <div className="ash">Click to explore this date</div>
        </div>
      )}
    </div>
  );
}

export function Desk({ go }: { go: (r: string) => void }) {
  const { state, meta, set, unpin, openPin, body } = useStore();
  const ov = usePost<Overview>("/api/overview", { ...body, value: state.value }, 300);
  const dv = usePost<Diversification>("/api/diversification", body);
  const req: ScenarioRequest = useMemo(() => ({ ...body, value: state.value, ...state.stress }), [JSON.stringify(body), state.value, state.stress]); // eslint-disable-line react-hooks/exhaustive-deps
  const sc = useLive<Scenario>("/api/scenario", req, 150);
  const synthetic = meta.data_mode === "synthetic";
  const p = meta.portfolios.find((q) => q.key === state.portfolio);
  const o = ov.data?.observed, s = sc.data, dvd = dv.data;

  const series = useMemo(() => dvd ? { dates: dvd.series.map((r) => Date.parse(r.date)), corr: dvd.series.map((r) => r.mean_pair_correlation) } : null, [dvd]);
  const lastCorr = series?.corr.filter((v): v is number => v != null).slice(-1)[0];
  const contributions = useMemo(() => dvd ? [...dvd.contributions].sort((a, b) => b.risk_contribution - a.risk_contribution) : [], [dvd]);
  const maxBreaks = o ? Math.max(...Object.values(o.totals).map((t) => t.breaches)) : 1;
  const expected = o ? Object.values(o.totals)[0]?.expected ?? 0 : 0;

  return (
    <main className="ws" id="main">
      <div style={{ display: "flex", justifyContent: "space-between", gap: 24, alignItems: "flex-end", flexWrap: "wrap" }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 10, minWidth: 0 }}>
          <div className="cap">Your portfolio{synthetic ? " · synthetic market" : ""}</div>
          <label style={{ display: "flex", alignItems: "baseline", gap: 14, flexWrap: "wrap" }}>
            <span className="sr-only">Portfolio</span>
            <select className="title" value={state.portfolio} onChange={(e) => set({ portfolio: e.target.value })}
              style={{ background: "transparent", border: 0, borderBottom: "1px solid var(--hairline-strong)", color: "var(--ivory)", padding: "0 4px 4px 0", cursor: "pointer", maxWidth: "100%" }}>
              {Object.keys(state.custom).length > 0 && <option value="custom" style={{ fontSize: 16, background: "var(--surface)" }}>Your portfolio</option>}
              {meta.portfolios.map((q) => <option key={q.key} value={q.key} style={{ fontSize: 16, background: "var(--surface)" }}>{q.name}</option>)}
            </select>
          </label>
          <p className="lede">{p ? `${p.description} ${p.allocation.length} holdings.` : `Your own mix of ${Object.keys(state.custom).length} holdings, built in Build.`}</p>
        </div>
        <div className="chips">
          <button className="chip" onClick={() => go("stress")}>Stress it →</button>
          <button className="chip" onClick={() => go("models")}>See which model breaks →</button>
          <button className="chip" onClick={() => go("correlation")}>Travel through its correlations →</button>
        </div>
      </div>

      <StaleNote stale={[sc, ov, dv].some((h) => h.data && !h.current)}
        loading={sc.loading || ov.loading || dv.loading} error={sc.error ?? ov.error ?? dv.error} />
      <div className="kpis">
        <div className={`kpi ${sc.data && !sc.current ? "is-stale" : ""}`}>
          <div className="label"><span>◇ <Term t="var">99% VaR</Term> · as calibrated</span><span>{horizonText((s?.settings ?? state.stress).horizon)}</span></div>
          <div className="value lg"><Tween value={s?.cases.calibrated.var99.value} format={money} /></div>
          <div className="sub">{pct((s?.cases.calibrated.var99.value ?? 0) / state.value, 1)} of {money(state.value)}</div>
        </div>
        <div className={`kpi ${sc.data && !sc.current ? "is-stale" : ""}`}>
          <div className="label"><span>◇ Under your stress</span><button className="linkish" style={{ fontSize: 12 }} onClick={() => go("stress")}>edit</button></div>
          <div className="value lg s"><Tween value={s?.cases.stressed.var99.value} format={money} /></div>
          <div className="sub">{settingsText(s?.settings ?? state.stress)}</div>
        </div>
        <div className={`kpi ${ov.data && !ov.current ? "is-stale" : ""}`}>
          <div className="label"><span>● Bell-curve limit <Term t="break">breaks</Term></span></div>
          <div className="value lg">{o ? <><Tween value={o.totals["Gaussian"]?.breaches} format={int} /><span className="ash" style={{ fontSize: 18 }}> / {Math.round(o.totals["Gaussian"]?.expected ?? 0)}</span></> : "—"}</div>
          <div className="sub">observed / designed, {o ? `${int(o.days)} days` : ""}</div>
        </div>
        <div className={`kpi ${dv.data && !dv.current ? "is-stale" : ""}`}>
          <div className="label"><span>● Average <Term t="corr">correlation</Term>, latest window</span></div>
          <div className="value lg">{lastCorr != null ? lastCorr.toFixed(2) : "—"}</div>
          <div className="sub">diversification ratio {dvd ? dvd.summary.diversification_ratio.toFixed(2) : "—"}</div>
        </div>
      </div>
      <Status loading={sc.loading || ov.loading || dv.loading} error={sc.error ?? ov.error ?? dv.error} />

      <div className="desk">
        <div style={{ display: "flex", flexDirection: "column", gap: 16, minWidth: 0 }}>
          <Panel title="● How often each model’s 99% limit broke" aside={<span className="hint">dashed line: designed {o ? Math.round(expected) : ""} · click a model to follow it everywhere</span>}>
            <div className="bars" role="group" aria-label="Select a model">
              {MODEL_ORDER.filter((m) => o?.totals[m]).map((m) => {
                const t = o!.totals[m], w = (t.breaches / Math.max(maxBreaks, expected) * 100);
                const sel = state.model === m;
                return (
                  <button key={m} className="bar-row" aria-pressed={sel} onClick={() => set({ model: m })}>
                    <span style={{ display: "flex", gap: 8, alignItems: "center" }}><ModelDot model={m} />{MODEL_STYLE[m].short}</span>
                    <span className="bar-track">
                      <span className="expected-mark" style={{ left: `${expected / Math.max(maxBreaks, expected) * 100}%` }} />
                      <span className="bar-fill" style={{ display: "block", width: `${w}%`, background: sel ? "var(--platinum)" : t.breaches / t.expected > 1.25 ? "var(--terracotta)" : "var(--stone)", opacity: sel ? 1 : 0.8 }} />
                    </span>
                    <span className="num" style={{ textAlign: "right" }}>{int(t.breaches)}</span>
                  </button>
                );
              })}
            </div>
            {o && <p className="hint" style={{ marginTop: 10 }}>{MODEL_STYLE[state.model]?.short}: {int(o.totals[state.model]?.breaches ?? 0)} breaks where {Math.round(o.totals[state.model]?.expected ?? 0)} were designed ({ratio((o.totals[state.model]?.breaches ?? 0) / (o.totals[state.model]?.expected || 1))}). <button className="linkish" onClick={() => go("models")}>Open in Model Lineup</button></p>}
          </Panel>

          <Panel title="● Average correlation between holdings" aside={<button className="linkish" style={{ fontSize: 12 }} onClick={() => go("correlation")}>Open Correlation →</button>}>
            {series ? <Spark dates={series.dates} values={series.corr} pinned={state.corrDate} onPick={(t) => { set({ corrDate: t }); go("correlation"); }} />
              : <div className="empty" style={{ height: 96 }} />}
            <p className="hint" style={{ marginTop: 8 }}>Rolling {dvd?.rolling_window_days ?? 63}-day windows{synthetic ? " of the synthetic history" : ""}. Click any point to explore that moment.</p>
          </Panel>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 16, minWidth: 0 }}>
          <Panel title="● Composition" aside={<button className="linkish" style={{ fontSize: 12 }} onClick={() => go("build")}>{state.portfolio === "custom" ? "Edit in Build →" : "Make your own →"}</button>}>
            {dvd ? <Treemap height={260} sizeLabel="of the money" onPick={() => go("build")}
              tiles={contributions.map((c) => ({ id: c.label, label: c.name, size: c.weight, shade: c.risk_contribution / Math.max(1e-9, contributions[0]?.risk_contribution ?? 1),
                note: `${pct(c.risk_contribution, 1)} of risk` }))} /> : <div className="empty" style={{ height: 260 }} />}
            <p className="hint" style={{ marginTop: 8 }}>Tile size is money; a lighter tile carries more of the <Term t="risk">risk</Term>.</p>
          </Panel>
          <Panel title="● Where the risk comes from" aside={<span className="hint">{dvd ? `${dvd.summary.window_start} to ${dvd.summary.window_end}` : ""}</span>}>
            <div className="list-row ash" style={{ borderTop: 0, fontSize: 12 }}><span>Holding</span><span className="num">weight</span><span className="num">risk share</span></div>
            {contributions.slice(0, 7).map((c) => (
              <div className="list-row" key={c.label}>
                <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{c.name}</span>
                <span className="num ash">{pct(c.weight, 1)}</span>
                <span className="num">{pct(c.risk_contribution, 1)}</span>
              </div>
            ))}
            {contributions.length > 7 && <p className="hint" style={{ marginTop: 8 }}>{contributions.length - 7} more in Correlation. Risk share is each holding’s contribution to portfolio volatility.</p>}
          </Panel>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 16, minWidth: 0 }}>
          <Panel title="◇ Kept scenarios" aside={<button className="linkish" style={{ fontSize: 12 }} onClick={() => go("stress")}>Stress Lab →</button>}>
            {state.pins.length === 0 ? <div className="empty">Nothing kept yet. In the Stress Lab, press <kbd>K</kbd> to keep a scenario and compare it here.</div> : (
              <div className="pins">
                {state.pins.map((q) => (
                  <div className="pin" key={q.id}>
                    <button className="x" aria-label={`Remove scenario ${q.letter}`} onClick={() => unpin(q.id)}>×</button>
                    <span className="tag">◇ {q.letter}</span>
                    <span className="num" style={{ fontSize: 22, color: "var(--champagne)" }}>{money(q.stressed.var99 == null ? null : q.stressed.var99 * state.value)}</span>
                    <span className="hint">{q.portfolio !== state.portfolio ? `${q.portfolioName} · ` : ""}×{q.settings.vol_multiplier.toFixed(2)} · {Math.round(q.settings.corr_stress * 100)}% · {horizonText(q.settings.horizon)} · P(&gt;10%) {prob(q.stressed.over10)}</span>
                    <button className="linkish" style={{ fontSize: 12, alignSelf: "flex-start" }} onClick={() => { openPin(q); go("stress"); }}>Reopen</button>
                  </div>
                ))}
              </div>
            )}
          </Panel>
          <Panel title="Explore">
            <div className="asks">
              <button className="ask" onClick={() => go("build")}>Build a portfolio and watch its risk move →</button>
              <button className="ask" onClick={() => go("stress")}>What happens if everything moves together? →</button>
              <button className="ask" onClick={() => go("models")}>Which model’s limit held up best, and when? →</button>
              <button className="ask" onClick={() => { set({ corrRange: null }); go("correlation"); }}>How has diversification changed over time? →</button>
            </div>
          </Panel>
        </div>
      </div>
    </main>
  );
}
