"""Acquire one source vintage and parse the two named daily return panels."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO, StringIO
import re
from urllib.request import Request, urlopen
from zipfile import ZipFile

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Source:
    url: str
    width: int
    expected_sha256: str | None = None


BASE = "https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/"
SOURCES = {
    "archive49": Source(BASE + "ftp_202412/49_Industry_Portfolios_daily_CSV.zip", 49,
                        "18c29af8ef5b7eb41a8d8e6c7653ac9319c9d3e7c27d88c252432fd1e08e2342"),
    "current49": Source(BASE + "ftp/49_Industry_Portfolios_Daily_CSV.zip", 49),
    "current12": Source(BASE + "ftp/12_Industry_Portfolios_Daily_CSV.zip", 12),
}
TITLES = {"value": "Average Value Weighted Returns -- Daily",
          "equal": "Average Equal Weighted Returns -- Daily"}


def download(source):
    request = Request(source.url, headers={"User-Agent": "BlackSwan-Research/0.1"})
    with urlopen(request, timeout=45) as response:
        return response.read()


def read_panel(lines, title, width):
    positions = [i for i, line in enumerate(lines) if line.strip() == title]
    if len(positions) != 1:
        raise ValueError(f"Expected one section headed {title!r}.")
    start = positions[0] + 1
    end = start + 1
    while end < len(lines) and lines[end].strip():
        end += 1
    header = [name.strip() for name in lines[start].split(",")]
    if header[0] or len(header) != width + 1 or len(set(header)) != len(header):
        raise ValueError("Unexpected industry header.")
    if end == start + 1:
        raise ValueError("No daily observations.")
    for row in lines[start + 1:end]:
        if row.count(",") != width or not re.fullmatch(r"\s*\d{8}\s*", row.split(",", 1)[0]):
            raise ValueError("Invalid daily row.")
    raw = pd.read_csv(StringIO("\n".join(lines[start:end])), index_col=0)
    raw.columns = header[1:]
    raw.index = pd.to_datetime(raw.index.astype(str), format="%Y%m%d")
    if raw.index.has_duplicates or not raw.index.is_monotonic_increasing:
        raise ValueError("Daily dates must be unique and increasing.")
    raw = raw.astype("float64")
    counts = {str(m): int(raw.eq(m).sum().sum()) for m in (-99.99, -999)}
    data = raw.replace([-99.99, -999], np.nan) / 100
    values = data.to_numpy()
    if np.isinf(values).any() or (values < -1).any():
        raise ValueError("Invalid simple return after unit conversion.")
    incomplete = data.isna().any(axis=1)
    stats = {
        "rows": len(data), "columns": width, "labels": list(data.columns),
        "first_date": str(data.index[0].date()), "last_date": str(data.index[-1].date()),
        "sentinels": counts, "blank_cells": int(raw.isna().sum().sum()),
        "missing_cells": int(data.isna().sum().sum()),
        "incomplete_rows": int(incomplete.sum()),
        "last_incomplete_date": str(data.index[incomplete][-1].date()) if incomplete.any() else None,
        "missing_cells_since_1984": int(data.loc["1984":].isna().sum().sum()),
    }
    return data, stats


def ingest(source, payload):
    digest = sha256(payload).hexdigest()
    if source.expected_sha256 and digest != source.expected_sha256:
        raise ValueError("Archive checksum differs from the Phase 0 snapshot.")
    with ZipFile(BytesIO(payload)) as archive:
        files = [p for p in archive.namelist() if p.lower().endswith(".csv")]
        if len(files) != 1:
            raise ValueError("Expected one CSV in the provider ZIP.")
        lines = archive.read(files[0]).decode("latin1").splitlines()
    panels, audits = {}, {}
    for key, title in TITLES.items():
        panels[key], audits[key] = read_panel(lines, title, source.width)
    if not panels["value"].index.equals(panels["equal"].index) or not panels["value"].columns.equals(panels["equal"].columns):
        raise ValueError("The two sections disagree on date or industry labels.")
    audit = {"url": source.url, "sha256": digest, "zip_bytes": len(payload), "member": files[0],
             "provider_header": lines[0], "panels": audits}
    return panels["value"], audit
