"""Phase I-B / M5 development-period evaluation (1987-2020). Writes aggregate statistics only.

Usage: py -3.12 phase1b_study.py [--output evidence/phase1b_development_r1]
The source file is parsed and audited whole, then truncated to 2020 (analytics.development_panel) before any
forecast or score is computed; the reserved 2021-2024 period is never scored, displayed or used.

Revision r1 (2026-12-16, after ChatGPT's review): D-016 97.5% rank, input guards, McNeil-Frey p-value convention,
H2 gate. The original evidence in evidence/phase1b_development/ is preserved unchanged.
"""
import argparse
import json
from pathlib import Path

import pandas as pd

from blackswan import intelligence as mi
from blackswan.analytics import development_panel
from blackswan.cache import load_source_bytes
from blackswan.data import SOURCES, ingest
from blackswan.presets import load_presets
from blackswan.protocol import canonical_hash, load_protocol

PREREGISTERED = ("equal_49", "tech_comms", "fin_re")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="evidence/phase1b_development_r1")
    out = Path(parser.parse_args().output)
    out.mkdir(parents=True, exist_ok=True)
    panel = development_panel(ingest(SOURCES["archive49"], load_source_bytes("archive49"))[0])
    presets = load_presets()
    sets = {key: mi.model_set(panel, presets[key].weights) for key in PREREGISTERED}
    table, draws, point = mi.contrasts({k: s.var99 for k, s in sets.items()})
    sensitivity, draws60, point60 = mi.contrasts({k: s.var99 for k, s in sets.items()}, block=60)
    hyp = mi.hypotheses(table, draws, point)
    frames = {"contrasts_block20": table, "contrasts_block60_sensitivity": sensitivity}
    var_rows, es_rows, rel_rows, anatomy = [], [], [], []
    for key, s in sets.items():
        var_rows.append(mi.var_scorecard(s.var99).reset_index().assign(portfolio=key))
        es_rows.append(mi.es_scorecard(s.es).reset_index().assign(portfolio=key))
        for by in ("vol_state", "corr_state"):
            rel_rows.append(mi.reliability(s.var99, s.states, by=by).assign(portfolio=key, dimension=by))
        anatomy.append({"portfolio": key, **mi.breach_anatomy(s.var99)})
    frames.update({"var99_scorecard": pd.concat(var_rows), "es975_scorecard": pd.concat(es_rows),
                   "reliability_by_condition": pd.concat(rel_rows), "breach_anatomy": pd.DataFrame(anatomy)})
    frames["h2_denominator_diagnostics"] = pd.concat(
        [mi.denominator_diagnostics(draws).reset_index().assign(block=20),
         mi.denominator_diagnostics(draws60).reset_index().assign(block=60)])
    frames["es975_coherence"] = pd.DataFrame(
        [{"portfolio": key, "model": m, "days": len(s.es),
          "incoherent_pairs_es_below_var": int((s.es[f"{m} ES"] < s.es[f"{m} VaR"]).sum())}
         for key, s in sets.items() for m in mi.ES_MODELS])
    for name, frame in frames.items():
        frame.to_csv(out / f"{name}.csv", index=False, float_format="%.10g")
    hyp.to_csv(out / "hypotheses.csv", float_format="%.10g")
    mi.hypotheses(sensitivity, draws60, point60).to_csv(out / "hypotheses_block60_sensitivity.csv",
                                                        float_format="%.10g")
    protocol = load_protocol(Path("protocol/protocol.json"))
    dates = sets["equal_49"].var99.index
    (out / "run_manifest.json").write_text(json.dumps({
        "protocol_version": protocol["protocol_version"], "protocol_status": protocol["status"],
        "protocol_sha256": canonical_hash(protocol), "first_date": str(dates[0].date()),
        "last_date": str(dates[-1].date()), "days": len(dates), "portfolios": list(PREREGISTERED),
        "revision": "r1 (2026-12-16): corrections agreed after ChatGPT's M1-M5 review; see "
                    "docs/reviews/2026-12-16-claude-response-and-correction-plan.md",
        "note": "Development period only; aggregate statistics. Mathematics and implementation independently "
                "checked by ChatGPT; real-data results reproduced by Claude only (D-006)."}, indent=2) + "\n")
    print(hyp.to_string())
    print(f"Aggregate evidence saved in {out}")


if __name__ == "__main__":
    main()
