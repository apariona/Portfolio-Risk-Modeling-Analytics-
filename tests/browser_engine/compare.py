"""Check that the browser engine (Pyodide) answers exactly as the native server does.

Usage: python tests/browser_engine/compare.py <requests.json> <pyodide_out.json>   (BLACKSWAN_DATA=synthetic)
Status codes, structure, strings and every integer must match exactly. Floating-point values may differ only by
rounding between NumPy builds (relative difference at most 1e-6, far below anything the interface displays)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))     # the repository root, wherever this is run from

from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402

TOLERANCE = 1e-6
client = TestClient(app, raise_server_exceptions=False)
requests = json.load(open(sys.argv[1], encoding="utf-8"))
browser = json.load(open(sys.argv[2], encoding="utf-8"))
problems, stats = [], {"numbers": 0, "identical": 0, "max_rel": 0.0}


def compare(a, b, where):
    if isinstance(a, bool) or isinstance(b, bool) or not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
        if isinstance(a, dict) and isinstance(b, dict):
            if set(a) != set(b):
                problems.append(f"{where}: keys differ {sorted(set(a) ^ set(b))[:5]}")
            for k in a.keys() & b.keys():
                compare(a[k], b[k], f"{where}.{k}")
        elif isinstance(a, list) and isinstance(b, list):
            if len(a) != len(b):
                problems.append(f"{where}: length {len(a)} vs {len(b)}")
            for i, (x, y) in enumerate(zip(a, b)):
                compare(x, y, f"{where}[{i}]")
        elif a != b:
            problems.append(f"{where}: {ascii(a)[:60]} vs {ascii(b)[:60]}")
        return
    stats["numbers"] += 1
    if a == b:
        stats["identical"] += 1
        return
    if isinstance(a, int) and isinstance(b, int):
        problems.append(f"{where}: integer {a} vs {b}")
        return
    rel = abs(a - b) / max(abs(a), abs(b))
    stats["max_rel"] = max(stats["max_rel"], rel)
    if rel > TOLERANCE:
        problems.append(f"{where}: {a} vs {b} (relative {rel:.2g})")


for (method, path, body), got in zip(requests, browser, strict=True):
    native = client.get(path) if method == "GET" else client.post(path, json=body)
    label = f"{method} {path} {json.dumps(body)[:50] if body else ''}"
    if native.status_code != got["status"]:
        problems.append(f"{label}: status {native.status_code} vs {got['status']}")
    a, b = native.json(), got["body"]
    if isinstance(a, dict) and isinstance(a.get("detail"), list):      # FastAPI validation errors: same messages
        a, b = [d["msg"] for d in a["detail"]], [d["msg"] for d in b["detail"]]
    compare(a, b, label)

print(f"{len(requests)} requests; {stats['numbers']:,} numbers, {stats['identical']:,} bit-identical; "
      f"largest relative difference {stats['max_rel']:.2g}")
if problems:
    print("\n".join(problems[:40]))
    sys.exit(1)
print("Browser engine matches the native server.")
