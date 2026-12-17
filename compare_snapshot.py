"""Compare a normal archive run to the Phase 0 reference aggregates."""
import json
from pathlib import Path
import pandas as pd


def main():
    expected = Path("evidence/archive49")
    actual = Path("runs/archive49")
    for name in ["scores.csv", "diversification.csv", "score_intervals.csv"]:
        pd.testing.assert_frame_equal(pd.read_csv(actual / name), pd.read_csv(expected / name),
                                      check_exact=False, atol=1e-8, rtol=1e-8)
    name = "data_audit.json"
    if json.loads((actual / name).read_text()) != json.loads((expected / name).read_text()):
        raise ValueError("Archive metadata differs.")
    print("PASS | archive checksum, scores, diversification and score intervals match.")


if __name__ == "__main__":
    main()
