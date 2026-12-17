"""Private local cache of the pinned provider ZIP, verified by SHA-256 on every read.

The cache lives in data/, which Git ignores. It is the user's own copy, downloaded
from the provider on their machine; it must never be committed or redistributed.
"""
from hashlib import sha256
from pathlib import Path

from .data import SOURCES, download

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_source_bytes(key="archive49", data_dir=DATA_DIR, fetch=download):
    source = SOURCES[key]
    if not source.expected_sha256:
        raise ValueError("Only checksum-pinned sources are cached.")
    path = Path(data_dir) / f"{key}-{source.expected_sha256[:16]}.zip"
    if path.is_file():
        payload = path.read_bytes()
        if sha256(payload).hexdigest() == source.expected_sha256:
            return payload
    payload = fetch(source)
    if sha256(payload).hexdigest() != source.expected_sha256:
        raise ValueError("Downloaded archive does not match the pinned checksum.")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".part")
    temporary.write_bytes(payload)
    temporary.replace(path)
    return payload
