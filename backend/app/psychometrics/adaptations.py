"""Draft language overlays preserve item IDs and original scoring."""

import hashlib
import json
from functools import lru_cache
from pathlib import Path

from .instrument import Instrument

ROOT = Path(__file__).resolve().parents[3] / "datasets" / "translated"


@lru_cache(maxsize=8)
def adaptation(instrument: str, version: str, digest: str, language: str) -> tuple[dict, str]:
    if language not in ("ru", "kk") or instrument not in ("ipip-neo-120", "ipip-neo-300"):
        raise ValueError("Unknown adaptation")
    name = f"{instrument}.{language}.draft.json"
    manifest = json.loads((ROOT / "manifest.json").read_bytes())
    raw = (ROOT / name).read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    if actual != manifest[name]:
        raise ValueError("Adaptation checksum mismatch")
    data = json.loads(raw)
    if (data["instrument"], data["base_version"], data["source_sha256"], data["language"]) != (
        instrument,
        version,
        digest,
        language,
    ):
        raise ValueError("Adaptation does not belong to this instrument")
    return data, actual


def adaptation_for(bank: Instrument, digest: str, language: str) -> tuple[dict, str]:
    data, actual = adaptation(bank.instrument, bank.version, digest, language)
    if set(data["items"]) != {item.id for item in bank.items} or len(data["response_scale"]) != 5:
        raise ValueError("Incomplete adaptation")
    return data, actual
