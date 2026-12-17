import { useEffect, useRef } from "react";
import type { Meta } from "../api";

/** Methodology drawer (DESIGN_SPEC §5): available from every workspace; Escape or the close button dismisses it. */
export function Method({ meta, onClose }: { meta: Meta; onClose: () => void }) {
  const close = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const prev = document.activeElement as HTMLElement | null;
    close.current?.focus();
    const key = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", key);
    return () => { window.removeEventListener("keydown", key); prev?.focus(); };
  }, [onClose]);
  return (
    <>
      <div className="drawer-scrim" onClick={onClose} />
      <aside className="drawer" role="dialog" aria-modal="true" aria-labelledby="mth-title">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "start" }}>
          <h2 id="mth-title">Methodology</h2>
          <button ref={close} className="btn" onClick={onClose} aria-label="Close methodology">Close ✕</button>
        </div>
        <p>Protocol {meta.protocol.version} ({meta.protocol.status}).</p>
        <h3>Data</h3>
        {meta.data_mode === "synthetic" && <p><strong style={{ color: "var(--ivory)" }}>This session uses synthetic data.</strong> {meta.data_notice} Sector names, portfolios and every figure are generated; the methods below are unchanged. The real-data description that follows applies to local real-data mode only.</p>}
        <p>Kenneth R. French’s 49 industry portfolios, daily value-weighted returns, December 2024 archive. Evidence runs from {meta.evidence_period[0]} to {meta.evidence_period[1]}. The 2021–2024 holdout was scored once, under the frozen protocol 1.0.0, outside this application (see docs/HOLDOUT_RESULTS.md); the application never loads it, and no screen or request can reach it.</p>
        <h3>● Observed evidence</h3>
        <p>Each day, every model forecasts a one-day 99% loss limit using only earlier data (500-day windows; EWMA λ = 0.94). A break is a loss beyond the limit. Break rates are compared with the designed 1% using exact binomial intervals (which assume independent breaches; cells with fewer than 5 expected breaks are not judged), Kupiec and Christoffersen tests, and quantile loss; Expected Shortfall uses the FZ0 score. Market conditions are classified from information available that day.</p>
        <ul>{Object.entries(meta.models).map(([k, m]) => <li key={k}><strong style={{ color: "var(--ivory)" }}>{m.label}.</strong> {m.description}.</li>)}</ul>
        <h3>◇ Hypothetical scenarios</h3>
        <p>Monte Carlo simulation of 10,000 paths with a fixed seed. Normal and fat-tailed (multivariate Student-t) generators match the calibrated covariance exactly; historical replay resamples 10-day blocks. Stress scales volatilities by k and moves every correlation toward +1: ρ′ = ρ + λ(1 − ρ). If the requested covariance cannot be achieved exactly, the scenario is refused rather than approximated.</p>
        <h3>Three kinds of uncertainty</h3>
        <p><strong style={{ color: "var(--ivory)" }}>Sampling:</strong> distribution-free order-statistic intervals for VaR, whose coverage is exact for continuous loss distributions (historical replay can produce ties, making it approximate); approximate batch-means intervals for Expected Shortfall; Wilson intervals for tail probabilities at loss thresholds fixed before simulating, which are pointwise, not simultaneous. The comparison with the calibrated VaR reports plain shares of simulated paths, because that threshold is itself estimated. <strong style={{ color: "var(--ivory)" }}>Model:</strong> visible by changing generator, window and stress; not in any interval. <strong style={{ color: "var(--ivory)" }}>Real-world:</strong> not measurable by simulation. Tail figures are modelled probabilities, not predictions of how often losses occur in actual markets.</p>
        <h3>Verification</h3>
        <p>{meta.verification}</p>
        <h3>Language</h3>
        <p>“Fell within the 95% binomial reference interval” reports a test outcome. It does not establish that a model is reliable.</p>
      </aside>
    </>
  );
}
