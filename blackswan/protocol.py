"""Load, validate and hash the versioned evaluation protocol (protocol/protocol.json)."""
from hashlib import sha256
import json
from pathlib import Path
import sys

STATUSES = {"draft", "frozen"}
REQUIRED = ["protocol_version", "status", "data", "periods", "forecast", "models",
            "portfolios", "scoring", "uncertainty"]


def load_protocol(path):
    protocol = json.loads(Path(path).read_text(encoding="utf-8"))
    missing = [key for key in REQUIRED if key not in protocol]
    if missing:
        raise ValueError(f"Protocol is missing: {', '.join(missing)}")
    if protocol["status"] not in STATUSES:
        raise ValueError(f"Protocol status must be one of {sorted(STATUSES)}.")
    for name, portfolio in protocol["portfolios"].items():
        weights = portfolio.get("weights")
        if weights is not None and abs(sum(weights.values()) - 1) > 1e-10:
            raise ValueError(f"Portfolio {name} weights must sum to 1.")
    return protocol


def canonical_hash(protocol):
    """SHA-256 of the protocol serialized with sorted keys and no insignificant whitespace,
    so formatting changes do not alter the hash but any content change does."""
    text = json.dumps(protocol, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return sha256(text.encode("utf-8")).hexdigest()


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "protocol/protocol.json"
    loaded = load_protocol(target)
    print(f"{target} | status {loaded['status']} | version {loaded['protocol_version']} | sha256 {canonical_hash(loaded)}")
