import { useEffect, useMemo, useState, type ReactNode } from "react";
import { useLive, type GeneratorStrip, type Scenario, type ScenarioRequest } from "../api";
import { money, pct, prob, int, horizonText, HORIZONS } from "../format";
import { Distribution, lossPhrase, MODE_PREFIX, shareBeyond, toLoss, type DistLayer } from "../charts/Distribution";
import { Exceedance } from "../charts/Exceedance";
import { LETTERS, MAX_PINS, pinFromScenario, Tween, useStore, type Pin, type StressSettings } from "../store";
import { Info, Panel, StaleNote, Status, Term } from "../components/ui";

const DASHES = ["6 3", "2 3", "8 3 2 3", "1 2"];
const signed = (x: number) => `${x >= 0 ? "+" : "−"}${Math.abs(x * 100).toFixed(0)}%`;

export function settingsText(s: StressSettings) {
  const vol = s.vol_multiplier === 1 ? "volatility as calibrated" : `volatility ×${s.vol_multiplier.toFixed(2)}`;
  const corr = s.corr_stress === 0 ? "correlations as calibrated" : s.corr_stress === 1 ? "every correlation pushed to 1" : `correlations pulled ${Math.round(s.corr_stress * 100)}% of the way to 1`;
  return `${vol}, ${corr}`;
}

const GENS = [
  { id: "gaussian", name: "Normal", note: "Bell-curve returns: extreme days are rare." },
  { id: "student_t", name: "Fat tails", note: "Same volatility, but extreme days come more often." },
  { id: "bootstrap", name: "Replay", note: "Resamples 10-day blocks of the calibration window." },
] as const;
const volMeaning = (v: number) => v === 1 ? "Moves as large as in the calibration window" : v > 1
  ? `Every move ${Math.round((v - 1) * 100)}% larger than calibrated` : `Every move ${Math.round((1 - v) * 100)}% smaller than calibrated`;
const corrMeaning = (c: number) => c === 0 ? "Correlations as calibrated" : c === 1 ? "Everything moves in lockstep"
  : `Correlations pulled ${Math.round(c * 100)}% of the way to 1`;

/** A large, labelled slider: big value, plain meaning, clickable markers, keyboard as a native range. */
function BigSlider({ label, value, min, max, step, display, meaning, ticks, onChange, stress }: {
  label: string; value: number; min: number; max: number; step: number; display: string; meaning: ReactNode;
  ticks: { v: number; l: string }[]; onChange: (v: number) => void; stress?: boolean;
}) {
  const at = (v: number) => ((v - min) / (max - min)) * 100;
  return (
    <div className="bigslider">
      <div className="bs-head"><span className="bs-label">{label}</span><span className={`bs-val num ${stress ? "s" : ""}`}>{display}</span></div>
      <input className={`big-range ${stress ? "" : "plain"}`} type="range" min={min} max={max} step={step} value={value} aria-label={label}
        aria-valuetext={display} style={{ ["--fill" as string]: `${at(value)}%` }} onChange={(e) => onChange(+e.target.value)} />
      <div className="bs-ticks">
        {ticks.map((t) => (
          <button key={t.l} style={{ left: `${at(t.v)}%` }} className={`${value === t.v ? "on" : ""} ${t.v === min ? "first" : t.v === max ? "last" : ""}`}
            onClick={() => onChange(t.v)}>{t.l}</button>
        ))}
      </div>
      <div className="bs-meaning">{meaning}</div>
    </div>
  );
}

const GEN_SHORT = { gaussian: "normal", student_t: "fat tails", bootstrap: "replay" } as const;
const compact = (x: StressSettings) => `${GEN_SHORT[x.generator]} · ×${x.vol_multiplier.toFixed(2)} · ${Math.round(x.corr_stress * 100)}% · ${horizonText(x.horizon)}`;

export function StressLab({ openMethod }: { openMethod: () => void }) {
  const { state, meta, set, setStress, pin, unpin, openPin, portfolioName, body } = useStore();
  const s = state.stress;
  const req: ScenarioRequest = useMemo(() => ({ ...body, value: state.value, ...s }), [JSON.stringify(body), state.value, s]); // eslint-disable-line react-hooks/exhaustive-deps
  const live = useLive<Scenario>("/api/scenario", req);
  const gens = useLive<GeneratorStrip>("/api/scenario/generators", req, 600);
  const [cursor, setCursor] = useState<number | null>(null);
  const [showPins, setShowPins] = useState(true);
  const d = live.data;
  const stale = !!d && !live.current;             // updating, refused, or an echo that no longer matches the settings
  const value = state.value;
  const activePreset = Object.entries(meta.saved_scenarios).find(([, p]) =>
    p.generator === s.generator && p.vol_multiplier === s.vol_multiplier && p.corr_stress === s.corr_stress)?.[0];

  const layers: DistLayer[] = useMemo(() => {
    if (!d) return [];
    const h = d.histogram;
    const out: DistLayer[] = [
      { id: "cal", label: "◇ As calibrated", kind: "calibrated", ...toLoss(h.edges, h.calibrated, h.beyond.calibrated, d.value) },
      { id: "str", label: "◇ Stressed", kind: "stressed", ...toLoss(h.edges, h.stressed, h.beyond.stressed, d.value) },
    ];
    if (showPins) state.pins.forEach((p, i) => out.push({ id: p.id, label: `◇ ${p.letter}`, kind: "pin", edges: p.hist.edges,
      counts: p.hist.stressed, above: p.hist.above, below: p.hist.below, dash: DASHES[i % DASHES.length] }));
    return out;
  }, [d, state.pins, showPins]);

  const keep = () => {
    if (!d || !live.current) return;              // never keep a result that does not belong to the current settings
    const remaining = state.pins.length >= MAX_PINS ? state.pins.slice(1) : state.pins;   // the oldest gives way
    const used = new Set(remaining.map((p) => p.letter));
    pin(pinFromScenario(d, LETTERS.find((l) => !used.has(l)) ?? LETTERS[0], { ...s }, body.weights));
  };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      if (e.key.toLowerCase() !== "k" || e.metaKey || e.ctrlKey || e.altKey || /INPUT|SELECT|TEXTAREA/.test(el.tagName)) return;
      keep();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });
  const load = (p: Pin) => openPin(p);

  const cal = d?.cases.calibrated, str = d?.cases.stressed;
  const synthetic = meta.data_mode === "synthetic";
  // Questions, each answered by moving the controls: the user sees the answer form on the charts.
  const asks = [
    { q: "…every holding moved in lockstep?", on: s.corr_stress === 1 && s.vol_multiplier === 1, run: () => setStress({ corr_stress: 1, vol_multiplier: 1 }) },
    { q: "…markets were twice as volatile?", on: s.vol_multiplier === 2 && s.corr_stress === 0, run: () => setStress({ vol_multiplier: 2, corr_stress: 0 }) },
    { q: "…both happened at once?", on: s.vol_multiplier === 2 && s.corr_stress === 1, run: () => setStress({ vol_multiplier: 2, corr_stress: 1 }) },
    { q: "…we looked a full quarter ahead?", on: s.horizon === 63, run: () => setStress({ horizon: 63 }) },
    { q: "…returns had no fat tails?", on: s.generator === "gaussian", run: () => setStress({ generator: "gaussian" }) },
    { q: `…we replayed ${synthetic ? "past days of this history" : "real past days"} instead?`, on: s.generator === "bootstrap", run: () => setStress({ generator: "bootstrap" }) },
    { q: "…we calibrated on the whole history?", on: s.regime === meta.regimes[1], run: () => setStress({ regime: meta.regimes[1] }) },
  ];
  const th = state.threshold;
  const lead = layers.find((l) => l.kind === "stressed");
  const thHead = th != null && lead ? shareBeyond(lead, th) : null;
  const thRead = thHead && layers.length ? layers.map((l) => ({ l, ...shareBeyond(l, th as number) })) : null;

  return (
    <main className="ws" id="main">
      <div style={{ display: "flex", justifyContent: "space-between", gap: 24, alignItems: "flex-end", flexWrap: "wrap" }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <div className="cap">◇ Hypothetical · {portfolioName} · {horizonText(s.horizon)} · not a forecast</div>
          <h1 className="title">Stress Lab</h1>
        </div>
        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
          <Status loading={live.loading} error={live.error} stale={stale} />
          <button className="btn primary" onClick={keep} disabled={!d || !live.current}>Keep this scenario <kbd style={{ color: "var(--ink)", borderColor: "#999" }}>K</kbd></button>
        </div>
      </div>

      <div className="lab">
        <aside className="sticky lab-side" aria-label="Scenario controls">
          <Panel className="shock" title={<h2 className="side-h">Shape the shock</h2>}
            aside={<button className="linkish" onClick={() => setStress({ vol_multiplier: 1, corr_stress: 0 })} disabled={s.vol_multiplier === 1 && s.corr_stress === 0}>Back to calm</button>}>
            <div className="presets big">
              {Object.entries(meta.saved_scenarios).map(([k, p]) => (
                <button key={k} className="preset" aria-pressed={activePreset === k}
                  onClick={() => setStress({ generator: p.generator, vol_multiplier: p.vol_multiplier, corr_stress: p.corr_stress })}>
                  {p.label}<small>×{p.vol_multiplier.toFixed(1)} · {Math.round(p.corr_stress * 100)}%</small>
                </button>
              ))}
            </div>
            <BigSlider label="Volatility" value={s.vol_multiplier} min={0.25} max={5} step={0.05} stress
              display={`×${s.vol_multiplier.toFixed(2)}`} meaning={volMeaning(s.vol_multiplier)}
              ticks={[{ v: 0.25, l: "×0.25" }, { v: 1, l: "×1" }, { v: 2, l: "×2" }, { v: 3, l: "×3" }, { v: 5, l: "×5" }]}
              onChange={(v) => setStress({ vol_multiplier: v })} />
            <BigSlider label="Correlation stress" value={s.corr_stress} min={0} max={1} step={0.05} stress
              display={`${Math.round(s.corr_stress * 100)}%`}
              meaning={<>{corrMeaning(s.corr_stress)} · average correlation <span className="num">{d?.average_correlation.calibrated?.toFixed(2) ?? "—"}</span> → <span className="num" style={{ color: "var(--champagne)" }}>{d?.average_correlation.stressed?.toFixed(2) ?? "—"}</span></>}
              ticks={[{ v: 0, l: "as calibrated" }, { v: 0.5, l: "halfway" }, { v: 1, l: "lockstep" }]}
              onChange={(v) => setStress({ corr_stress: v })} />
          </Panel>

          <Panel title={<h2 className="side-h">Over how long?</h2>} aside={<span className="num side-val">{horizonText(s.horizon)}</span>}>
            <div className="seg big" role="group" aria-label="Horizon">
              {Object.entries(HORIZONS).map(([h, l]) => (
                <button key={h} aria-pressed={s.horizon === +h} onClick={() => setStress({ horizon: +h })}>{l}</button>
              ))}
            </div>
            <input className="big-range plain" type="range" min={1} max={63} step={1} value={s.horizon} aria-label="Horizon in trading days"
              style={{ ["--fill" as string]: `${((s.horizon - 1) / 62) * 100}%`, marginTop: 14 }} onChange={(e) => setStress({ horizon: +e.target.value })} />
            <p className="hint">Or drag for any horizon from 1 to 63 trading days.</p>
          </Panel>

          <Panel title={<h2 className="side-h">How returns are drawn</h2>}>
            <div className="gens" role="group" aria-label="Return generator">
              {GENS.map((g) => (
                <button key={g.id} className="gen" aria-pressed={s.generator === g.id} onClick={() => setStress({ generator: g.id })}>
                  <span className="gen-name">{g.name}</span><span className="gen-note">{g.note}</span>
                </button>
              ))}
            </div>
            <label className="ctl" style={{ marginTop: 16 }}>
              <span className="ctl-h" style={{ fontSize: 13 }}>Calibrated on</span>
              <select className="select big" value={s.regime} onChange={(e) => setStress({ regime: e.target.value })}>
                {meta.regimes.map((r) => <option key={r}>{r}</option>)}
              </select>
            </label>
          </Panel>

          <Panel title={<h2 className="side-h">What if…</h2>}>
            <div className="asks">
              {asks.map((a) => (
                <button key={a.q} className="ask" aria-pressed={a.on} onClick={a.run}>{a.q}</button>
              ))}
            </div>
            <p className="hint" style={{ marginTop: 10 }}>10,000 paths with a fixed seed, so every change you see comes from the settings alone.</p>
          </Panel>
        </aside>

        <div className={`lab-grid ${stale ? "stale-grid" : ""}`}>
          {stale && <div className="stale-row full"><StaleNote stale loading={live.loading} error={live.error} /></div>}
          {d && cal && str && (
            <p className="sentence full">
              With {settingsText(d.settings)}, the {horizonText(d.settings.horizon)} 99% loss limit moves from <b><Tween value={cal.var99.value} format={money} /></b> to <b className="s"><Tween value={str.var99.value} format={money} /></b>.{" "}
              <b className="s"><Tween value={d.reference.stressed.count} format={int} /></b> of {int(d.reference.stressed.paths)} stressed paths lose more than the calibrated limit, where <b>{int(d.reference.calibrated.count)}</b> would by design.
            </p>
          )}
          <div className="kpis full">
            <div className="kpi" style={{ gridColumn: "span 2" }}>
              <div className="label"><span>◇ <Term t="var">99% VaR</Term> · stressed</span>{cal?.var99.value && str?.var99.value ? <span className="delta">{signed(str.var99.value / cal.var99.value - 1)} vs calibrated</span> : null}</div>
              <div className="value lg s"><Tween value={str?.var99.value} format={money} /></div>
              <div className="sub">as calibrated <span className="num" style={{ color: "var(--ivory)" }}><Tween value={cal?.var99.value} format={money} /></span> · interval {money(str?.var99.lower)}–{money(str?.var99.upper)}</div>
            </div>
            <div className="kpi"><div className="label"><span>◇ <Term t="es">97.5% ES</Term> · stressed</span></div><div className="value s"><Tween value={str?.es975.value} format={money} /></div><div className="sub">calibrated {money(cal?.es975.value)}</div></div>
            <div className="kpi"><div className="label">◇ Chance of losing &gt;10%</div><div className="value s"><Tween value={str?.over10.probability} format={(v) => prob(v)} /></div><div className="sub">calibrated {cal ? prob(cal.over10.probability) : "—"}</div></div>
            <div className="kpi"><div className="label">◇ Worst of 10,000</div><div className="value s"><Tween value={str?.worst} format={money} /></div><div className="sub">calibrated {money(cal?.worst)}</div></div>
          </div>

          <Panel className="stressed" title="Where 10,000 simulated outcomes land"
            aside={<div className="legend">
              <span><span className="swatch" style={{ border: "1.5px solid var(--ivory)" }} />As calibrated</span>
              <span><span className="swatch" style={{ background: "repeating-linear-gradient(45deg, var(--champagne) 0 2px, transparent 2px 5px)", border: "1.5px solid var(--champagne)" }} />Stressed</span>
              {state.pins.length > 0 && <button className="chip" aria-pressed={showPins} onClick={() => setShowPins(!showPins)}>Kept scenarios {state.pins.map((p) => p.letter).join(" ")}</button>}
            </div>}>
            {d && layers.length > 0 ? (
              <Distribution layers={layers} value={value} threshold={th} onThreshold={(t) => set({ threshold: t })} cursor={cursor} onCursor={setCursor}
                label={`Distribution of ${horizonText(d.settings.horizon)} losses, calibrated and stressed`}
                refs={[
                  ...(cal?.var99.value ? [{ x: cal.var99.value / d.value, label: `99% VaR as calibrated ${money(cal.var99.value)}`, color: "var(--ivory)" }] : []),
                  ...(str?.var99.value ? [{ x: str.var99.value / d.value, label: `stressed ${money(str.var99.value)}`, color: "var(--champagne)" }] : []),
                ]} />
            ) : <div className="empty" style={{ height: 300 }}>Simulating…</div>}
            <div style={{ display: "flex", justifyContent: "space-between", gap: 16, flexWrap: "wrap", marginTop: 8, alignItems: "center" }}>
              {thRead ? (
                <p className="sentence" style={{ fontSize: 13 }}>
                  {lossPhrase(thHead!.edge, thHead!.inclusive, value)}{thHead!.mode !== "exact" ? <span className="ash"> (nearest bin edge to your line)</span> : null}: {thRead.map(({ l, share, mode, edge }, i) => {
                    const shifted = mode === "exact" && edge !== thHead!.edge;
                    return <span key={l.id}>{i > 0 && " · "}{l.label.replace("◇ ", "")} <b className={l.kind === "calibrated" ? "" : "s"}>{shifted ? "≈ " : MODE_PREFIX[mode]}{prob(share)}</b>{(mode !== "exact" || shifted) && <span className="ash"> at {money(edge * value)}</span>}</span>;
                  })}
                  {" "}<button className="linkish" onClick={() => set({ threshold: null })}>clear</button>
                </p>
              ) : <p className="hint">Hover to read any loss. Click or drag to keep a line; it stays as you change the stress.</p>}
              <Info onClick={openMethod} />
            </div>
          </Panel>

          <div className="two">
            <Panel className="stressed" title="Tail lens: chance of losing more than…" aside={<span className="hint">log scale · 95% sampling bands</span>}>
              {d ? <Exceedance loss={d.tail.loss} calibrated={d.tail.calibrated} stressed={d.tail.stressed} value={d.value}
                cursor={cursor} onCursor={setCursor} threshold={th} /> : <div className="empty" style={{ height: 230 }} />}
            </Panel>
            <Panel title="Same stress, three generators" aside={<Status loading={gens.loading} error={gens.error} />}>
              <table className="data">
                <thead><tr><th scope="col">Generator</th><th scope="col">◇ 99% VaR calibrated</th><th scope="col">◇ stressed</th></tr></thead>
                <tbody>
                  {(gens.data && gens.current && live.current && gens.data.settings_key === d?.settings_key ? gens.data.rows : []).map((r) => (
                    <tr key={r.generator} className={r.generator === s.generator ? "sel click" : "click"} onClick={() => setStress({ generator: r.generator })}>
                      <th scope="row">{r.label}</th><td>{money(r.calibrated)}</td><td style={{ color: "var(--champagne)" }}>{money(r.stressed)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="hint" style={{ marginTop: 10 }}>Differences between rows come from the generator alone. Click a row to switch.</p>
            </Panel>
          </div>

          <Panel className="full" title={`Kept scenarios (${state.pins.length} of ${MAX_PINS})`}
            aside={<span className="hint">Stored in this browser. Figures rescale with the portfolio value.</span>}>
            {state.pins.length === 0 ? (
              <div className="empty">Keep a scenario to compare it with others. Each one remembers its portfolio and settings and can be reopened at any time.</div>
            ) : (
              <div className="table-wrap">
                <table className="data">
                  <thead><tr><th scope="col">Scenario</th><th scope="col">◇ 99% VaR</th><th scope="col">◇ 97.5% ES</th><th scope="col">P(loss &gt; 10%)</th><th scope="col">Beyond calibrated limit</th><th scope="col">Worst</th><th scope="col">Avg corr.</th><th scope="col"><span className="sr-only">Actions</span></th></tr></thead>
                  <tbody>
                    {d && (
                      <tr className="sel">
                        <th scope="row"><span className="num" style={{ color: "var(--champagne)" }}>Now</span> <span className="ash">· {compact(s)}</span></th>
                        <td style={{ color: "var(--champagne)" }}>{money(str?.var99.value)}</td><td>{money(str?.es975.value)}</td>
                        <td>{str ? prob(str.over10.probability) : "—"}</td><td>{prob(d.reference.stressed.probability)}</td><td>{money(str?.worst)}</td>
                        <td>{d.average_correlation.stressed?.toFixed(2) ?? "—"}</td><td />
                      </tr>
                    )}
                    {state.pins.map((p) => (
                      <tr key={p.id}>
                        <th scope="row"><span className="num" style={{ color: "var(--champagne)" }}>{p.letter}</span> <span className="ash">· {p.portfolio !== state.portfolio ? `${p.portfolioName} · ` : ""}{compact(p.settings)}</span></th>
                        <td style={{ color: "var(--champagne)" }}>{money(p.stressed.var99 == null ? null : p.stressed.var99 * value)}</td>
                        <td>{money(p.stressed.es975 == null ? null : p.stressed.es975 * value)}</td>
                        <td>{prob(p.stressed.over10)}</td><td>{prob(p.beyondCalibratedVar)}</td><td>{money(p.stressed.worst * value)}</td>
                        <td>{p.corr.stressed?.toFixed(2) ?? "—"}</td>
                        <td style={{ display: "flex", gap: 6, justifyContent: "flex-end" }}>
                          <button className="btn" onClick={() => load(p)}>Open</button>
                          <button className="btn" aria-label={`Remove scenario ${p.letter}`} onClick={() => unpin(p.id)}>×</button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Panel>
          <p className="hint full">{d?.uncertainty} Calibrated on {d?.calibration.regime ?? s.regime}{d ? ` (${d.calibration.start} to ${d.calibration.end})` : ""}. {pct(0.99, 0)} VaR is the loss exceeded on 1% of paths.</p>
        </div>
      </div>
    </main>
  );
}

