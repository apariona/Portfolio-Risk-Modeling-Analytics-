import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { useLive, usePost, type Diversification, type Overview, type Scenario, type ScenarioRequest } from "../api";
import { horizonText, int, money, pct } from "../format";
import { Tween, useStore } from "../store";
import { Treemap, type Tile } from "../charts/Treemap";
import { MODEL_STYLE, Panel, StaleNote, Status, Term, useDelta } from "../components/ui";

const ANN = Math.sqrt(252);
type Weights = Record<string, number>;
const clean = (w: Weights) => Object.fromEntries(Object.entries(w).filter(([, v]) => v > 0).map(([k, v]) => [k, Math.round(v * 10) / 10]));

function Delta({ d, format }: { d: number | null; format: (v: number) => string }) {
  if (d == null || Math.abs(d) < 1e-9) return null;
  return <span className="delta" key={d} style={{ animation: "rise .35s var(--ease)" }}>{d > 0 ? "▲" : "▼"} {format(Math.abs(d))}</span>;
}

function Metric({ label, value, format, compare, compareName, stressed, sub, ready = true }: {
  label: ReactNode; value: number | null | undefined; format: (v: number) => string;
  compare?: number | null; compareName?: string; stressed?: boolean; sub?: ReactNode; ready?: boolean;
}) {
  const d = useDelta(value, ready);
  return (
    <div className={`kpi ${ready ? "" : "is-stale"}`} aria-busy={!ready}>
      <div className="label"><span>{label}</span>{ready && <Delta d={d} format={format} />}</div>
      <div className={`value ${stressed ? "s" : ""}`}><Tween value={value} format={format} /></div>
      <div className="sub">{sub}{compare != null && compareName ? <>{sub ? " · " : ""}{compareName} {format(compare)}</> : null}</div>
    </div>
  );
}

export function Builder({ go }: { go: (r: string) => void }) {
  const { state, meta, set } = useStore();
  const custom = state.custom;
  const total = Object.values(custom).reduce((a, b) => a + b, 0);
  const names = useMemo(() => Object.fromEntries(meta.industries.map((i) => [i.label, i.name])), [meta]);
  const groups = useMemo(() => [...new Set(meta.industries.map((i) => i.group).filter(Boolean))] as string[], [meta]);
  const [filter, setFilter] = useState<string>("all");
  const [q, setQ] = useState("");
  const [focus, setFocus] = useState<string | null>(null);
  const [sizeBy, setSizeBy] = useState<"weight" | "risk">("weight");
  const [compareKey, setCompareKey] = useState(meta.default_portfolio);
  const rows = useRef<Record<string, HTMLDivElement | null>>({});

  const write = (w: Weights) => set({ custom: clean(w), portfolio: "custom" });
  const fromPreset = (key: string) => {
    const p = meta.portfolios.find((x) => x.key === key);
    if (!p) return;
    const top = Math.max(...p.allocation.map((h) => h.weight));      // largest holding at mid-slider
    write(Object.fromEntries(p.allocation.map((h) => [h.label, (h.weight / top) * 50])));
  };
  useEffect(() => {   // first visit: start from the portfolio in view, so nothing jumps
    if (total <= 0) fromPreset(state.portfolio === "custom" ? meta.default_portfolio : state.portfolio);
    else if (state.portfolio !== "custom") set({ portfolio: "custom" });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const hasCustom = total > 0;
  const portfolioBody = hasCustom ? { portfolio: "custom", weights: custom } : null;
  const req: ScenarioRequest = useMemo(() => ({ portfolio: "custom", weights: custom, value: state.value, ...state.stress }),
    [JSON.stringify(custom), state.value, state.stress]); // eslint-disable-line react-hooks/exhaustive-deps
  const cmpReq: ScenarioRequest = useMemo(() => ({ portfolio: compareKey, weights: null, value: state.value, ...state.stress }), [compareKey, state.value, state.stress]);
  const sc = useLive<Scenario>("/api/scenario", hasCustom ? req : cmpReq, 120);
  const dv = usePost<Diversification>("/api/diversification", portfolioBody, 120);
  const ov = usePost<Overview>("/api/overview", portfolioBody ? { ...portfolioBody, value: state.value } : null, 450);
  const cmpSc = useLive<Scenario>("/api/scenario", cmpReq, 300);
  const cmpDv = usePost<Diversification>("/api/diversification", { portfolio: compareKey, weights: null }, 300);
  const cmpName = meta.portfolios.find((p) => p.key === compareKey)?.name ?? compareKey;

  const risk = useMemo(() => Object.fromEntries((dv.data?.contributions ?? []).map((c) => [c.label, c])), [dv.data]);
  const maxRisk = Math.max(1e-9, ...Object.values(risk).map((c) => c.risk_contribution));
  const held = Object.entries(custom).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]);
  const tiles: Tile[] = held.map(([k, v]) => ({
    id: k, label: names[k] ?? k,
    size: sizeBy === "weight" ? v : Math.max(0, risk[k]?.risk_contribution ?? 0),
    shade: (risk[k]?.risk_contribution ?? 0) / maxRisk,
    note: risk[k] ? `${pct(risk[k].risk_contribution, 1)} of risk` : undefined,
  }));
  const list = meta.industries.filter((i) => (filter === "all" || (filter === "held" ? custom[i.label] > 0 : i.group === filter))
    && (!q || i.name.toLowerCase().includes(q.toLowerCase())));
  const s = sc.data && hasCustom ? sc.data : undefined;
  const summary = dv.data?.summary;
  const breaks = ov.data?.observed.totals[state.model];
  const pick = (id: string) => { setFocus(id); setFilter((f) => (f === "all" || f === "held" ? f : "all")); rows.current[id]?.scrollIntoView({ block: "nearest", behavior: "smooth" }); };

  // Experiments: one-click changes to the mix. They apply weights; they draw no conclusions.
  const experiments: { label: string; run: () => void; ok: boolean }[] = [
    { label: "Spread across all 49", ok: true, run: () => write(Object.fromEntries(meta.industries.map((i) => [i.label, 50]))) },
    { label: "Keep only the 3 largest", ok: held.length > 3, run: () => write(Object.fromEntries(held.slice(0, 3))) },
    { label: "Double the riskiest holding", ok: held.length > 1 && !!dv.data, run: () => {
      const top = [...held].sort((a, b) => (risk[b[0]]?.risk_contribution ?? 0) - (risk[a[0]]?.risk_contribution ?? 0))[0];
      if (top) write({ ...custom, [top[0]]: Math.min(100, top[1] * 2) });
    } },
    { label: `Add the calmest holding of ${cmpName}`, ok: !!cmpDv.data, run: () => {
      // Calmest = lowest standalone volatility in the comparison portfolio's existing risk profile.
      const pool = (cmpDv.data?.contributions ?? []).filter((c) => !(custom[c.label] > 0)).sort((a, b) => a.standalone_vol - b.standalone_vol)[0];
      if (pool) write({ ...custom, [pool.label]: Math.max(5, total / Math.max(1, held.length)) });
    } },
  ];

  return (
    <main className="ws" id="main">
      <div style={{ display: "flex", justifyContent: "space-between", gap: 24, alignItems: "flex-end", flexWrap: "wrap" }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <div className="cap">Your portfolio · {held.length} holding{held.length === 1 ? "" : "s"}{meta.data_mode === "synthetic" ? " · synthetic industries, not real market data" : ""}</div>
          <h1 className="title">Build a portfolio</h1>
          <p className="lede">Move any slider and every number on this page, and in every other workspace, follows. See where your money sits and where your risk really comes from.</p>
        </div>
        <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
          <Status loading={sc.loading || dv.loading || ov.loading} error={hasCustom ? sc.error ?? dv.error ?? ov.error : undefined} />
          <button className="btn" onClick={() => go("stress")} disabled={!hasCustom}>Stress it →</button>
          <button className="btn" onClick={() => go("models")} disabled={!hasCustom}>Test the models on it →</button>
        </div>
      </div>

      <div className="builder">
        <aside className="sticky panel builder-list" aria-label="Holdings">
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button className="btn" onClick={() => write(Object.fromEntries((held.length ? held.map(([k]) => k) : meta.industries.map((i) => i.label)).map((k) => [k, 50])))}>Equal weight</button>
            <button className="btn" onClick={() => {
              const pool = [...meta.industries].sort(() => Math.random() - 0.5).slice(0, 5 + Math.floor(Math.random() * 6));
              write(Object.fromEntries(pool.map((i) => [i.label, 5 + Math.round(Math.random() * 45)])));
            }}>Random mix</button>
            <button className="btn" onClick={() => write({})}>Clear</button>
          </div>
          <label className="ctl">
            <span className="ctl-h">Start again from</span>
            <select className="select" value="" onChange={(e) => e.target.value && fromPreset(e.target.value)}>
              <option value="">Choose a ready-made portfolio…</option>
              {meta.portfolios.map((p) => <option key={p.key} value={p.key}>{p.name}</option>)}
            </select>
          </label>
          {meta.data_mode === "synthetic" && (
            <p className="hint synth-note" role="note">
              <b>Synthetic industries.</b> The names are illustrative labels only. The returns are generated, not market history,
              and are not calibrated to how these industries actually behave: all seven groups share identical parameters.
            </p>
          )}
          <input className="input" placeholder="Search holdings" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search holdings" />
          <div className="chips" role="group" aria-label="Show">
            {["all", "held", ...groups].map((g) => (
              <button key={g} className="chip" style={{ minHeight: 28, padding: "2px 10px" }} aria-pressed={filter === g} onClick={() => setFilter(g)}>
                {g === "all" ? "All" : g === "held" ? `Held (${held.length})` : g}
              </button>
            ))}
          </div>
          <div className="hold-list">
            {list.map((i) => {
              const v = custom[i.label] ?? 0, w = total > 0 ? v / total : 0;
              return (
                <div key={i.label} ref={(el) => { rows.current[i.label] = el; }} className={`hold ${v > 0 ? "in" : ""} ${focus === i.label ? "focus" : ""}`}
                  onMouseEnter={() => setFocus(i.label)}>
                  <button className="hold-name" onClick={() => write({ ...custom, [i.label]: v > 0 ? 0 : 25 })} aria-pressed={v > 0}
                    title={v > 0 ? "Remove" : "Add"}>{v > 0 ? "●" : "○"} {i.name}</button>
                  <span className="num hold-pct">{v > 0 ? pct(w, 1) : ""}</span>
                  <input type="range" min={0} max={100} step={1} value={v} aria-label={`${i.name} weight`}
                    onChange={(e) => write({ ...custom, [i.label]: +e.target.value })} onFocus={() => setFocus(i.label)} />
                </div>
              );
            })}
          </div>
          <p className="hint">Sliders set relative points; weights are the points divided by their total.</p>
        </aside>

        <div style={{ display: "flex", flexDirection: "column", gap: 16, minWidth: 0 }}>
          {!hasCustom ? (
            <div className="empty" style={{ padding: 40, textAlign: "center" }}>Add a holding to begin. Or press <b>Random mix</b> and see what you get.</div>
          ) : (
            <>
              <StaleNote stale={[sc, dv, ov].some((h) => h.data && !h.current)}
                loading={sc.loading || dv.loading || ov.loading} error={sc.error ?? dv.error ?? ov.error} what="mix" />
              <div className="kpis">
                <Metric ready={sc.current} label={<>◇ <Term t="var">99% VaR</Term> · {horizonText((s?.settings ?? state.stress).horizon)}</>} value={s?.cases.calibrated.var99.value} format={money}
                  compare={cmpSc.current ? cmpSc.data?.cases.calibrated.var99.value : null} compareName={cmpName} />
                <Metric ready={sc.current} label={<>◇ Under your <Term t="stress">stress</Term></>} stressed value={s?.cases.stressed.var99.value} format={money}
                  compare={cmpSc.current ? cmpSc.data?.cases.stressed.var99.value : null} compareName={cmpName} />
                <Metric ready={dv.current} label={<>● <Term t="vol">Volatility</Term>, last 500 days</>} value={summary ? summary.portfolio_vol * ANN : null} format={(v) => pct(v, 1)}
                  compare={cmpDv.current && cmpDv.data ? cmpDv.data.summary.portfolio_vol * ANN : null} compareName={cmpName} />
                <Metric ready={dv.current} label={<>● <Term t="dr">Diversification ratio</Term></>} value={summary?.diversification_ratio} format={(v) => v.toFixed(2)}
                  compare={cmpDv.current ? cmpDv.data?.summary.diversification_ratio : null} compareName={cmpName} />
                <Metric ready={ov.current} label={<>● {MODEL_STYLE[state.model]?.short} <Term t="break">breaks</Term></>} value={breaks?.breaches} format={int}
                  sub={breaks ? `designed ${Math.round(breaks.expected)} over 1987–2020` : "testing…"} />
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
                <span className="hint">▲▼ show what your last change did. Compare with
                  <select className="select" style={{ height: 28, marginLeft: 8 }} value={compareKey} onChange={(e) => setCompareKey(e.target.value)} aria-label="Compare with">
                    {meta.portfolios.map((p) => <option key={p.key} value={p.key}>{p.name}</option>)}
                  </select>
                </span>
                <span className="hint">◇ simulated with your Stress Lab settings · ● measured on {meta.data_mode === "synthetic" ? "the synthetic" : "the"} history</span>
              </div>

              <Panel className={dv.data && !dv.current ? "is-stale" : ""} title="Composition" aside={
                <div style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
                  <span className="hint">tile shade = <Term t="risk">share of risk</Term></span>
                  <div className="seg" role="group" aria-label="Tile size" style={{ minWidth: 240 }}>
                    <button aria-pressed={sizeBy === "weight"} onClick={() => setSizeBy("weight")}>Size by money</button>
                    <button aria-pressed={sizeBy === "risk"} onClick={() => setSizeBy("risk")}>Size by risk</button>
                  </div>
                </div>}>
                <Treemap tiles={tiles} height={420} focus={focus} onPick={pick} sizeLabel={sizeBy === "weight" ? "of the money" : "of the risk"} />
                <p className="hint" style={{ marginTop: 10 }}>Switch between money and risk and watch the tiles move: a holding can carry far more of the risk than of the money. Click a tile to find its slider.</p>
              </Panel>

              <div className="chips" aria-label="Experiments">
                <span className="cap" style={{ alignSelf: "center" }}>Try</span>
                {experiments.map((x) => <button key={x.label} className="chip" disabled={!x.ok} onClick={x.run}>{x.label}</button>)}
              </div>
            </>
          )}
        </div>

        {hasCustom && (
          <aside className="sticky builder-side">
            <Panel className={dv.data && !dv.current ? "is-stale" : ""} title={<h2>Money vs <Term t="risk">risk</Term></h2>} aside={<span className="hint">largest risk first</span>}>
              <div className="legend" style={{ marginBottom: 10 }}>
                <span><span className="swatch" style={{ border: "1px solid var(--stone)" }} />share of money</span>
                <span><span className="swatch" style={{ background: "var(--ivory)" }} />share of risk</span>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {[...held].sort((a, b) => (risk[b[0]]?.risk_contribution ?? 0) - (risk[a[0]]?.risk_contribution ?? 0)).slice(0, 12).map(([k, v]) => {
                  const w = v / total, r = risk[k]?.risk_contribution ?? 0, mx = Math.max(w, r, 0.0001);
                  const scale = Math.max(...held.map(([kk, vv]) => Math.max(vv / total, risk[kk]?.risk_contribution ?? 0)), mx);
                  return (
                    <button key={k} className={`mvr ${focus === k ? "on" : ""}`} onMouseEnter={() => setFocus(k)} onClick={() => pick(k)}>
                      <span className="mvr-name">{names[k]}</span>
                      <span className="mvr-bars">
                        <span style={{ width: `${(w / scale) * 100}%`, border: "1px solid var(--stone)" }} />
                        <span style={{ width: `${(r / scale) * 100}%`, background: "var(--ivory)" }} />
                      </span>
                      <span className="num mvr-num">{pct(w, 0)} / {pct(r, 0)}</span>
                    </button>
                  );
                })}
              </div>
              {held.length > 12 && <p className="hint" style={{ marginTop: 8 }}>{held.length - 12} smaller holdings not shown.</p>}
            </Panel>
            <Panel title="Kept for later">
              <p className="hint">Your mix is saved in this browser and is now the portfolio in every workspace. In the Stress Lab, press <kbd>K</kbd> to keep a scenario of it; kept scenarios remember these weights.</p>
            </Panel>
          </aside>
        )}
      </div>
    </main>
  );
}
