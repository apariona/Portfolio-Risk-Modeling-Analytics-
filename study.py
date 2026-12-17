"""Download or read one French ZIP; emit only aggregate diagnostics and scores."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

from blackswan.backtests import backtest_table
from blackswan.data import SOURCES, download, ingest
from blackswan.protocol import canonical_hash, load_protocol
from blackswan.risk import run_study
from blackswan.uncertainty import score_intervals

ROOT = Path(__file__).resolve().parent
PROTOCOL = ROOT / "protocol" / "protocol.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=SOURCES, default="archive49")
    parser.add_argument("--input", type=Path, help="Use a privately retained provider ZIP.")
    parser.add_argument("--out", type=Path, default=Path("runs"))
    parser.add_argument("--weight", nargs=2, action="append", metavar=("INDUSTRY", "FRACTION"),
                        help="Repeat for each holding, for example --weight Steel 0.6 --weight Mach 0.4")
    args = parser.parse_args()
    weights = None
    if args.weight:
        weights = {}
        for industry, fraction in args.weight:
            if industry in weights:
                parser.error(f"Duplicate industry: {industry}")
            try:
                weights[industry] = float(fraction)
            except ValueError:
                parser.error(f"Invalid weight for {industry}: {fraction}")
    source = SOURCES[args.source]
    payload = args.input.read_bytes() if args.input else download(source)
    panel, audit = ingest(source, payload)
    try:
        scores, correlations, daily = run_study(panel, weights)
    except ValueError as error:
        parser.error(str(error))
    out = args.out / args.source
    if weights is not None:
        allocation = json.dumps(weights, indent=2, sort_keys=True) + "\n"
        label = sha256(allocation.encode("utf-8")).hexdigest()[:16]
        out = out / f"portfolio-{label}"
    out.mkdir(parents=True, exist_ok=True)
    if weights is not None:
        (out / "weights.json").write_text(allocation, encoding="utf-8")
    (out / "data_audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    scores.to_csv(out / "scores.csv", index=False, float_format="%.9f")
    correlations.to_csv(out / "diversification.csv", index=False, float_format="%.9f")
    intervals = score_intervals(daily)
    intervals.to_csv(out / "score_intervals.csv", index=False, float_format="%.9f")
    # Significant-figure format keeps very small p-values visible.
    backtest_table(daily).to_csv(out / "backtests.csv", index=False, float_format="%.10g")
    protocol = load_protocol(PROTOCOL)
    manifest = {"protocol_path": PROTOCOL.relative_to(ROOT).as_posix(), "protocol_version": protocol["protocol_version"],
                "protocol_status": protocol["status"], "protocol_sha256": canonical_hash(protocol),
                "evaluation_first_date": str(daily.index[0].date()),
                "evaluation_last_date": str(daily.index[-1].date()), "evaluation_days": len(daily)}
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(audit["provider_header"])
    print(scores[scores.period == "All research dates"].to_string(index=False, float_format="{:.4f}".format))
    print(f"Aggregate evidence saved in {out}")


if __name__ == "__main__":
    main()
