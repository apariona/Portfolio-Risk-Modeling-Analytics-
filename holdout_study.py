"""Pre-registered holdout evaluation, 2021-2024 (protocol `holdout_analysis`; DECISIONS D-007, D-019 Stage 1).

    Dry run (default; never touches 2021-2024):
        py -3.12 holdout_study.py [--output runs/<folder>]
    The identical pipeline on a stand-in window inside the development period, 2017-01-01 to 2020-12-31, with the
    data truncated at 2020-12-31 before any forecast. Output goes to runs/ (git-ignored) and is NOT evidence. A dry
    run refuses any output folder inside evidence/, so it can never overwrite holdout (or any other) evidence.

    Authorized run (once, only after the protocol is jointly frozen):
        py -3.12 holdout_study.py --confirm <frozen protocol SHA-256>
    Order, each step before the next: (1) holdout.authorize (frozen status, committed FROZEN_SHA256 record, typed
    confirmation); (2) the run-start marker evidence/holdout_2021_2024/RUN_STARTED.json is created atomically and
    the run refuses if it, or any other file there, already exists; (3) only then is the source file read. The
    output location is fixed; --output is refused. A failed run leaves the marker in place: it is reported and
    diagnosed, and a second attempt needs joint approval (protocol run_once).

Aggregate statistics only; no daily series is written. Status: written by Claude, 2026-12-16; draft corrections
after ChatGPT's Stage 1 review; awaiting the joint freeze. Never run with --confirm before that.
"""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from blackswan import backtests
from blackswan import intelligence as mi
from blackswan.analytics import development_panel
from blackswan.cache import load_source_bytes
from blackswan.data import SOURCES, ingest
from blackswan.holdout import authorize
from blackswan.presets import load_presets
from blackswan.protocol import canonical_hash, load_protocol

ROOT = Path(__file__).resolve().parent
PROTOCOL = ROOT / "protocol" / "protocol.json"
EVIDENCE = ROOT / "evidence"
PORTFOLIOS = ("equal_49", "tech_comms", "fin_re")
HOLDOUT = ("2021-01-01", "2024-12-31")
DRY_RUN = ("2017-01-01", "2020-12-31")
HOLDOUT_OUTPUT = EVIDENCE / "holdout_2021_2024"
DRY_RUN_OUTPUT = ROOT / "runs" / "holdout_dryrun_2017_2020"
MARKER = "RUN_STARTED.json"

# Development `outcome` wording -> direction of the interval only. The holdout files carry no `outcome` column, so a
# holdout result can never be read as "supported" (protocol holdout_analysis.reporting_columns).
DIRECTION = {"supported": "interval entirely above 0", "contradicted": "interval entirely below 0",
             "inconclusive": "interval includes 0", "reported: V - C above 0": "interval entirely above 0",
             "reported: V - C below 0": "interval entirely below 0", "reported: interval includes 0": "interval includes 0"}


def direction(outcome):
    if outcome.startswith("not evaluable"):
        return outcome
    if outcome not in DIRECTION:
        raise ValueError(f"Unrecognized hypothesis outcome: {outcome}")
    return DIRECTION[outcome]


def replication(hypothesis, interval_direction):
    """Protocol `holdout_analysis.replication_rule`: the holdout can contradict a development result, never confirm."""
    if hypothesis == "H3":
        return "reported (no direction predicted)"
    if interval_direction.startswith("not evaluable"):
        return "not evaluable"
    if interval_direction == "interval entirely below 0":
        return "contradicted"
    return "not contradicted (the holdout cannot confirm)"


def holdout_hypotheses(table, draws, point):
    """H1-H3 with the development rules, reported as interval direction plus replication conclusion."""
    hyp = mi.hypotheses(table, draws, point)
    hyp["interval_direction"] = hyp["outcome"].map(direction)
    hyp["replication"] = [replication(h, d) for h, d in zip(hyp.index, hyp["interval_direction"])]
    return hyp.drop(columns="outcome")


def dry_run_output(out):
    out = Path(out).resolve()
    if out == EVIDENCE.resolve() or EVIDENCE.resolve() in out.parents:
        raise ValueError("A dry run never writes inside evidence/; use a folder under runs/.")
    out.mkdir(parents=True, exist_ok=True)
    return out


def start_authorized_run(out, protocol_sha256):
    """Create the run-start marker atomically (O_EXCL) before any data is read; refuse if a run has started."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise FileExistsError(f"{out} is not empty: the holdout is scored once (protocol run_once).")
    try:
        fd = os.open(out / MARKER, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise FileExistsError(f"{out / MARKER} exists: the holdout is scored once (protocol run_once).") from None
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "protocol_sha256": protocol_sha256,
                   "note": "Created before the source file was read. Not removed if the run fails."}, f, indent=2)
        f.write("\n")
    return out


def evaluate(panel, start, end, out, authorization=None, label="dry run", protocol_path=PROTOCOL):
    """Every analysis in `holdout_analysis`, for target dates in [start, end]. Writes aggregate CSVs to `out`."""
    out = Path(out)
    presets = load_presets(protocol_path)
    sets = {k: mi.model_set(panel, presets[k].weights, start=start, end=end, authorization=authorization)
            for k in PORTFOLIOS}
    var = {k: s.var99 for k, s in sets.items()}
    table, draws, point = mi.contrasts(var, authorization=authorization)
    table60, draws60, point60 = mi.contrasts(var, block=60, authorization=authorization)
    frames = {"contrasts_block20": table, "contrasts_block60_sensitivity": table60}
    var_rows, backtest_rows, es_rows, rel_rows, anatomy = [], [], [], [], []
    for key, s in sets.items():
        var_rows.append(mi.var_scorecard(s.var99, authorization=authorization).reset_index().assign(portfolio=key))
        backtest_rows.append(backtests.backtest_table(s.var99[["loss"] + mi.VAR_MODELS], authorization=authorization)
                             .assign(portfolio=key))
        es_rows.append(mi.es_scorecard(s.es, authorization=authorization).reset_index().assign(portfolio=key))
        for by in ("vol_state", "corr_state"):
            rel_rows.append(mi.reliability(s.var99, s.states, by=by, authorization=authorization)
                            .assign(portfolio=key, dimension=by))
        anatomy.append({"portfolio": key, **mi.breach_anatomy(s.var99, authorization=authorization)})
    frames.update({"var99_scorecard": pd.concat(var_rows), "var99_backtests": pd.concat(backtest_rows),
                   "es975_scorecard": pd.concat(es_rows), "reliability_by_condition": pd.concat(rel_rows),
                   "breach_anatomy": pd.DataFrame(anatomy)})
    frames["es975_coherence"] = pd.DataFrame(
        [{"portfolio": key, "model": m, "days": len(s.es),
          "incoherent_pairs_es_below_var": int((s.es[f"{m} ES"] < s.es[f"{m} VaR"]).sum())}
         for key, s in sets.items() for m in mi.ES_MODELS])
    frames["h2_denominator_diagnostics"] = pd.concat(
        [mi.denominator_diagnostics(draws).reset_index().assign(block=20),
         mi.denominator_diagnostics(draws60).reset_index().assign(block=60)])
    frames["h2_ratio_draws"] = pd.DataFrame([{"block": 20, **mi.h2_ratio_diagnostics(draws)},
                                             {"block": 60, **mi.h2_ratio_diagnostics(draws60)}])
    for name, frame in frames.items():
        frame.to_csv(out / f"{name}.csv", index=False, float_format="%.10g")
    holdout_hypotheses(table, draws, point).to_csv(out / "hypotheses.csv", float_format="%.10g")
    holdout_hypotheses(table60, draws60, point60).to_csv(out / "hypotheses_block60_sensitivity.csv",
                                                         float_format="%.10g")
    protocol = load_protocol(protocol_path)
    dates = sets["equal_49"].var99.index
    manifest = {"run": label, "protocol_version": protocol["protocol_version"], "protocol_status": protocol["status"],
                "protocol_sha256": canonical_hash(protocol), "first_date": str(dates[0].date()),
                "last_date": str(dates[-1].date()), "days": len(dates), "portfolios": list(PORTFOLIOS),
                "note": "Aggregate statistics only. Low power: see protocol holdout_analysis.power_statement. "
                        "Hypothesis files report interval_direction and replication; the holdout cannot confirm."}
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--confirm", help="frozen protocol SHA-256 (authorized holdout run only)")
    parser.add_argument("--output", help="dry runs only: a folder outside evidence/")
    args = parser.parse_args(argv)
    if args.confirm:
        if args.output:
            parser.error("--output is refused for the authorized run; it writes only to evidence/holdout_2021_2024.")
        authorization = authorize(PROTOCOL, args.confirm)          # (1) raises HoldoutLocked; no data read yet
        out = start_authorized_run(HOLDOUT_OUTPUT, args.confirm)   # (2) atomic marker; refuses a second run
        full, _ = ingest(SOURCES["archive49"], load_source_bytes("archive49"))   # (3) data
        manifest = evaluate(full.loc[:HOLDOUT[1]], *HOLDOUT, out, authorization, label="holdout (authorized)")
    else:
        out = dry_run_output(args.output or DRY_RUN_OUTPUT)
        panel = development_panel(ingest(SOURCES["archive49"], load_source_bytes("archive49"))[0])
        manifest = evaluate(panel, *DRY_RUN, out, None, label="dry run (stand-in window; not evidence)")
    print(json.dumps(manifest, indent=2))
    print(f"Aggregate output saved in {out}")


if __name__ == "__main__":
    main()
