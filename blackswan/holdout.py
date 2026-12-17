"""Application-level lock on the reserved 2021-2024 evaluation period.

The lock prevents accidental scoring. It is not a security boundary: anyone can
edit this file. Its purpose is to make any holdout evaluation deliberate,
explicit and tied to one frozen, hashed protocol.

The holdout start is a constant here, not a protocol setting, so editing a
draft protocol cannot move the boundary.
"""
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .protocol import canonical_hash, load_protocol

HOLDOUT_START = pd.Timestamp("2021-01-01")
FROZEN_RECORD = Path(__file__).resolve().parent.parent / "protocol" / "FROZEN_SHA256"


class HoldoutLocked(PermissionError):
    """Raised when scoring would touch reserved dates without authorization."""


@dataclass(frozen=True)
class HoldoutAuthorization:
    protocol_hash: str


def authorize(protocol_path, confirm_hash, frozen_record=FROZEN_RECORD):
    """Return an authorization only for a frozen protocol whose hash matches both
    the committed frozen record and the hash the operator typed to confirm."""
    protocol = load_protocol(protocol_path)
    if protocol.get("status") != "frozen":
        raise HoldoutLocked("The evaluation protocol is not frozen. Holdout scoring is unavailable.")
    record = Path(frozen_record)
    if not record.is_file():
        raise HoldoutLocked(f"No frozen-protocol record at {record}.")
    recorded = record.read_text(encoding="utf-8").strip()
    actual = canonical_hash(protocol)
    if actual != recorded:
        raise HoldoutLocked("Protocol content differs from the frozen record.")
    if confirm_hash != recorded:
        raise HoldoutLocked("Confirmation hash does not match the frozen protocol.")
    return HoldoutAuthorization(actual)


def check_dates(index, authorization=None):
    """Refuse a scoring input that contains reserved dates unless authorized.

    Only DatetimeIndex inputs are checked; synthetic positional fixtures pass."""
    if isinstance(index, pd.DatetimeIndex) and len(index) and index.max() >= HOLDOUT_START:
        if not isinstance(authorization, HoldoutAuthorization):
            raise HoldoutLocked(
                f"Scoring input contains dates on or after {HOLDOUT_START.date()}, which are reserved "
                "for the locked evaluation. See docs/DECISIONS.md (D-007).")
