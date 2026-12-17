"""Package the Python engine for the browser build: python web/engine/pack_engine.py <out.zip>

Includes the engine (blackswan/), the API layer (api/), the frozen protocol and the browser bridge. No data, no
evidence: the browser build runs on synthetic data only."""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
out = Path(sys.argv[1])
out.parent.mkdir(parents=True, exist_ok=True)
files = [(p, p.relative_to(ROOT).as_posix()) for d in ("api", "blackswan") for p in sorted((ROOT / d).glob("*.py"))]
files += [(p, p.relative_to(ROOT).as_posix()) for p in sorted((ROOT / "protocol").iterdir()) if p.is_file()]
files += [(p, p.relative_to(HERE).as_posix()) for p in sorted(HERE.rglob("*.py")) if p.name != "pack_engine.py"]
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for path, name in files:
        z.write(path, name)
print(f"{out}: {len(files)} files, {out.stat().st_size / 1024:.0f} KB")
