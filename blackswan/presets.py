"""Portfolio presets read from the evaluation protocol, so the app and the research use one definition."""
from dataclasses import dataclass
from pathlib import Path

from .protocol import load_protocol

PROTOCOL_PATH = Path(__file__).resolve().parent.parent / "protocol" / "protocol.json"
DISPLAY_DEFAULTS = {"equal_49": "49-Industry Benchmark"}


@dataclass(frozen=True)
class Preset:
    key: str
    display_name: str
    weights: dict | None      # None means equal weight across every industry (the Phase 0 benchmark path)
    role: str                 # benchmark | primary | secondary | exploratory
    description: str


def _role(status):
    status = status.lower()
    for role in ("exploratory", "primary", "secondary"):
        if role in status:
            return role
    return "benchmark" if "baseline" in status else "proposed"


def load_presets(protocol_path=PROTOCOL_PATH):
    protocol = load_protocol(protocol_path)
    presets = {}
    for key, spec in protocol["portfolios"].items():
        presets[key] = Preset(key, spec.get("display_name", DISPLAY_DEFAULTS.get(key, key)),
                              spec.get("weights"), _role(spec.get("status", "")), spec.get("description", ""))
    return presets
