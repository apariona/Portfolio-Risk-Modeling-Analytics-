import { useMemo, useState } from "react";
import { usePost, type ConditionRow, type Reliability, type ScorecardRow } from "../api";
import { int, ratio } from "../format";
import { useStore, type Condition } from "../store";
import { Info, MODEL_ORDER, MODEL_STYLE, ModelDot, Panel, StaleNote, Status } from "../components/ui";

type SortKey = "order" | "breaches" | "ratio" | "p_uc" | "quantile_loss_bp";
const pval = (p: number) => (p < 0.0001 ? "<0.0001" : p.toFixed(p < 0.01 ? 4 : 3));
const cellClass = (r: ConditionRow) => !r.judged ? "nj" : r.ratio_lower > 1 ? (r.ratio > 2 ? "hi2" : "hi") : r.ratio_upper < 1 ? "lo" : "ok";
const cellWord = (r: ConditionRow) => !r.judged ? "too few expected breaks to judge" : r.ratio_lower > 1 ? "more breaks than designed" : r.ratio_upper < 1 ? "fewer breaks than designed" : "consistent with design";
const COND_NAME: Record<Condition, string> = { vol_state: "Volatility", corr_state: "Correlation" };

export function Models({ openMethod, go }: { openMethod: () => void; go: (r: string) => void }) {
  const { state, meta, set, portfolioName, body } = useStore();
  const r = usePost<Reliability>("/api/reliability", body, 300);
  const [sort, setSort] = useState<{ key: SortKey; dir: 1 | -1 }>({ key: "order", dir: 1 });
  const [cell, setCell] = useState<ConditionRow | null>(null);
  const d = r.data;
  const rows = useMemo(() => {
    if (!d) return [] as ScorecardRow[];
    const base = [...d.var99].sort((a, b) => MODEL_ORDER.indexOf(a.model) - MODEL_ORDER.indexOf(b.model));
    if (sort.key === "order") return sort.dir === 1 ? base : base.reverse();
    const v = (x: ScorecardRow) => sort.key === "ratio" ? Math.abs(Math.log(x.breaches / x.expected)) : x[sort.key as Exclude<SortKey, "order" | "ratio">];
    return base.sort((a, b) => (v(a) - v(b)) * sort.dir);
  }, [d, sort]);
  const conds = useMemo(() => {
    if (!d) return { names: [] as string[], grid: new Map<string, ConditionRow>() };
    const list = d.reliability[state.condition];
    const names = [...new Set(list.map((x) => x.condition))];
    return { names, grid: new Map(list.map((x) => [`${x.model}|${x.condition}`, x])) };
  }, [d, state.condition]);
  const sel = d?.var99.find((x) => x.model === state.model);
  const selCells = conds.names.map((c) => conds.grid.get(`${state.model}|${c}`)).filter(Boolean) as ConditionRow[];
  const focus = cell ?? selCells.reduce<ConditionRow | null>((m, x) => (x.judged && (!m || x.ratio > m.ratio) ? x : m), null);
  const th = (key: SortKey, label: string) => (
    <th scope="col" aria-sort={sort.key === key ? (sort.dir === 1 ? "ascending" : "descending") : undefined}>
      <button className={`sortable ${sort.key === key ? "on" : ""}`} onClick={() => setSort({ key, dir: sort.key === key ? (-sort.dir as 1 | -1) : 1 })}>
        {label}{sort.key === key ? (sort.dir === 1 ? " ↑" : " ↓") : ""}
      </button>
    </th>
  );
  const an = d?.anatomy;
  const es = d?.es975 ?? [];

  return (
    <main className="ws" id="main">
      <div style={{ display: "flex", justifyContent: "space-between", gap: 24, alignItems: "flex-end", flexWrap: "wrap" }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <div className="cap">● Observed · {portfolioName} · {d ? `${d.period[0].slice(0, 4)}–${d.period[1].slice(0, 4)}, ${int(d.days)} days` : ""}</div>
          <h1 className="title">Model Lineup</h1>
          <p className="lede">Six ways to set tomorrow’s 99% loss limit, each tested on every day of the history. A well-built limit breaks on about 1 day in 100.</p>
        </div>
        <Status loading={r.loading} error={r.error} />
      </div>

      <StaleNote stale={!!d && !r.current} loading={r.loading} error={r.error} what="portfolio" />
      <div className={`models ${d && !r.current ? "is-stale" : ""}`}>
        <div style={{ display: "flex", flexDirection: "column", gap: 16, minWidth: 0 }}>
          <Panel className="flush">
            <div className="panel-h" style={{ padding: "16px 20px 0" }}>
              <h2>Scorecard: 99% Value at Risk</h2>
              <span className="hint">Click a row to follow that model through every workspace. Sort by any column.</span>
            </div>
            <div className="table-wrap">
              <table className="data">
                <thead><tr>{th("order", "Model")}{th("breaches", "Breaks")}<th scope="col">Designed</th>{th("ratio", "Observed ÷ designed")}{th("p_uc", "Kupiec p")}<th scope="col">Clustering p</th>{th("quantile_loss_bp", "Quantile loss (bp)")}</tr></thead>
                <tbody>
                  {rows.map((x) => (
                    <tr key={x.model} className={`click ${x.model === state.model ? "sel" : ""}`} onClick={() => set({ model: x.model })}
                      tabIndex={0} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); set({ model: x.model }); } }}
                      aria-selected={x.model === state.model}>
                      <th scope="row"><span style={{ display: "inline-flex", gap: 8, alignItems: "center" }}><ModelDot model={x.model} />{MODEL_STYLE[x.model]?.short ?? x.model}</span></th>
                      <td>{int(x.breaches)}</td><td className="ash">{x.expected.toFixed(1)}</td>
                      <td style={{ color: x.p_uc < 0.05 ? "var(--terracotta)" : undefined }}>{x.p_uc < 0.05 ? "⚠ " : ""}{ratio(x.breaches / x.expected)}</td>
                      <td>{pval(x.p_uc)}</td><td>{pval(x.p_ind)}</td><td>{x.quantile_loss_bp.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="hint" style={{ padding: "10px 20px 16px" }}>⚠ marks a break rate that the Kupiec test rejects at 5%. Lower quantile loss is better. {meta.data_mode === "synthetic" ? "Synthetic market: these are illustrative and say nothing about real markets." : ""}</p>
          </Panel>

          <Panel title={<h2>When do limits break? Breaks ÷ designed, by market condition</h2>}
            aside={<div className="seg" role="group" aria-label="Condition" style={{ minWidth: 220 }}>
              {(["vol_state", "corr_state"] as Condition[]).map((c) => <button key={c} aria-pressed={state.condition === c} onClick={() => { set({ condition: c }); setCell(null); }}>{COND_NAME[c]}</button>)}
            </div>}>
            <div className="table-wrap">
              <table className="data" onMouseLeave={() => setCell(null)}>
                <thead><tr><th scope="col">Model</th>{conds.names.map((c) => <th key={c} scope="col" style={{ textTransform: "capitalize" }}>{c}</th>)}</tr></thead>
                <tbody>
                  {MODEL_ORDER.filter((m) => conds.grid.has(`${m}|${conds.names[0]}`)).map((m) => (
                    <tr key={m} className={m === state.model ? "sel" : ""}>
                      <th scope="row"><button className="sortable" onClick={() => set({ model: m })} style={{ display: "inline-flex", gap: 8, alignItems: "center" }}><ModelDot model={m} />{MODEL_STYLE[m]?.short ?? m}</button></th>
                      {conds.names.map((c) => {
                        const x = conds.grid.get(`${m}|${c}`);
                        if (!x) return <td key={c}>—</td>;
                        return (
                          <td key={c}>
                            <button className={`cell ${cellClass(x)}`} style={{ border: cell === x ? "1px solid var(--platinum)" : undefined, cursor: "pointer", font: "inherit", color: "inherit" }}
                              onMouseEnter={() => setCell(x)} onFocus={() => setCell(x)} onClick={() => { set({ model: m }); setCell(x); }}
                              aria-label={`${MODEL_STYLE[m]?.short}, ${c}: ${x.breaches} breaks where ${x.expected.toFixed(1)} were designed, ${cellWord(x)}`}>
                              {x.judged ? ratio(x.ratio) : "n/j"}
                            </button>
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 16, flexWrap: "wrap", marginTop: 12, alignItems: "center" }}>
              <div className="legend">
                <span><span className="cell hi2" style={{ minWidth: 18, padding: 0, height: 12 }} />well above design</span>
                <span><span className="cell hi" style={{ minWidth: 18, padding: 0, height: 12 }} />above</span>
                <span><span className="cell ok" style={{ minWidth: 18, padding: 0, height: 12 }} />consistent</span>
                <span><span className="cell lo" style={{ minWidth: 18, padding: 0, height: 12 }} />below</span>
                <span><span className="cell nj" style={{ minWidth: 18, padding: 0, height: 12 }} />not judged (&lt;5 expected)</span>
              </div>
              <Info onClick={openMethod} />
            </div>
            {focus && (
              <p className="sentence" style={{ marginTop: 12, fontSize: 14 }}>
                {MODEL_STYLE[focus.model]?.short}, <span style={{ textTransform: "lowercase" }}>{focus.condition}</span> {COND_NAME[state.condition].toLowerCase()}: <b className={focus.judged && focus.ratio_lower > 1 ? "t" : ""}>{int(focus.breaches)}</b> breaks over {int(focus.days)} days, where <b>{focus.expected.toFixed(1)}</b> were designed{focus.judged ? <> (95% range for the ratio <b>{focus.ratio_lower.toFixed(2)}–{focus.ratio_upper.toFixed(2)}</b>)</> : ""}; {cellWord(focus)}.
              </p>
            )}
          </Panel>
        </div>

        <aside className="sticky">
          {sel && (
            <Panel title={<h2 style={{ display: "flex", gap: 8, alignItems: "center" }}><ModelDot model={sel.model} />{MODEL_STYLE[sel.model]?.short}</h2>}>
              <p className="hint" style={{ marginBottom: 12 }}>{meta.models[sel.model]?.description}</p>
              <div style={{ display: "flex", gap: 20, alignItems: "baseline" }}>
                <span className="num" style={{ fontSize: 34 }}>{int(sel.breaches)}</span>
                <span className="ash">breaks · {sel.expected.toFixed(1)} designed</span>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 14 }}>
                {selCells.map((x) => {
                  const max = Math.max(...selCells.map((q) => Math.max(q.breaches, q.expected)), 1);
                  return (
                    <div key={x.condition} style={{ display: "grid", gridTemplateColumns: "84px 1fr 44px", gap: 10, alignItems: "center", fontSize: 12 }}>
                      <span className="stone" style={{ textTransform: "capitalize" }}>{x.condition}</span>
                      <span className="bar-track">
                        <span className="expected-mark" style={{ left: `${x.expected / max * 100}%` }} />
                        <span className="bar-fill" style={{ display: "block", width: `${x.breaches / max * 100}%`, background: x.judged && x.ratio_lower > 1 ? "var(--terracotta)" : "var(--platinum)" }} />
                      </span>
                      <span className="num" style={{ textAlign: "right" }}>{x.breaches}</span>
                    </div>
                  );
                })}
              </div>
              <p className="hint" style={{ marginTop: 10 }}>Bars are breaks in each {COND_NAME[state.condition].toLowerCase()} condition; dashed ticks mark the designed count.</p>
              <div style={{ display: "flex", gap: 8, marginTop: 14, flexWrap: "wrap" }}>
                <button className="btn" onClick={() => go("stress")}>Stress this portfolio →</button>
              </div>
            </Panel>
          )}

          {an && (
            <Panel title="● Anatomy of the bell curve’s breaks">
              <div className="alloc" style={{ height: 18 }} aria-hidden="true">
                <span style={{ flexGrow: an.removed_by_volatility, background: "var(--stone)" }} />
                <span style={{ flexGrow: an.removed_only_by_correlation, background: "#8A8780" }} />
                <span style={{ flexGrow: an.not_removed - an.not_removed_but_fhs_holds, background: "var(--terracotta)" }} />
                <span style={{ flexGrow: an.not_removed_but_fhs_holds, background: "var(--platinum)" }} />
              </div>
              <div className="list-row" style={{ borderTop: 0, marginTop: 10 }}><span>All breaks</span><span /><span className="num">{an.base_breaches}</span></div>
              <div className="list-row"><span><span className="dot" style={{ background: "var(--stone)" }} /> Gone with fast volatility</span><span /><span className="num">{an.removed_by_volatility}</span></div>
              <div className="list-row"><span><span className="dot" style={{ background: "#8A8780" }} /> Gone only with fast correlation too</span><span /><span className="num">{an.removed_only_by_correlation}</span></div>
              <div className="list-row"><span><span className="dot" style={{ background: "var(--terracotta)" }} /> Remain</span><span /><span className="num">{an.not_removed - an.not_removed_but_fhs_holds}</span></div>
              <div className="list-row"><span><span className="dot" style={{ background: "var(--platinum)" }} /> Remain, but filtered historical holds</span><span /><span className="num">{an.not_removed_but_fhs_holds}</span></div>
              <p className="hint" style={{ marginTop: 8 }}>Fast correlation alone, applied first, removes {an.correlation_alone_removes}.</p>
            </Panel>
          )}

          {es.length > 0 && (
            <Panel title="● 97.5% Expected Shortfall">
              <table className="data">
                <thead><tr><th scope="col">Model</th><th scope="col">Breaks</th><th scope="col">Severity</th><th scope="col">p</th></tr></thead>
                <tbody>{es.map((x) => (
                  <tr key={String(x.model)} className={x.model === state.model ? "sel" : ""}>
                    <th scope="row">{MODEL_STYLE[String(x.model)]?.short ?? x.model}</th><td>{x.breaches}</td>
                    <td>{typeof x.severity_ratio === "number" ? x.severity_ratio.toFixed(2) : "—"}</td>
                    <td>{typeof x.p_value === "number" ? pval(x.p_value) : "—"}</td>
                  </tr>))}</tbody>
              </table>
              <p className="hint" style={{ marginTop: 8 }}>Severity: average loss beyond the 97.5% limit ÷ the shortfall forecast (1 is ideal).</p>
            </Panel>
          )}
        </aside>
      </div>

      {d && (
        <Panel title="● Pre-registered hypotheses (development period)" aside={d.hypotheses.available ? <span className="hint">These concern the protocol’s own portfolios, whichever portfolio is in view.</span> : undefined}>
          {d.hypotheses.available ? (
            <table className="data">
              <thead><tr><th scope="col">Hypothesis</th><th scope="col">Estimate</th><th scope="col">Interval</th><th scope="col">Result</th></tr></thead>
              <tbody>{d.hypotheses.block20.map((h) => (
                <tr key={h.id}><th scope="row"><span className="num">{h.id}</span> <span className="stone">{h.statement}</span></th>
                  <td>{h.estimate.toFixed(3)}</td><td>[{h.lower.toFixed(3)}, {h.upper.toFixed(3)}] <span className="ash">{h.interval}</span></td><td>{h.outcome}</td></tr>
              ))}</tbody>
            </table>
          ) : <p className="hint">{d.hypotheses.reason}</p>}
        </Panel>
      )}
    </main>
  );
}
