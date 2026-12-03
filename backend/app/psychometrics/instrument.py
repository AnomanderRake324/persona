from collections import Counter
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

DOMAINS: tuple[str, ...] = ("O", "C", "E", "A", "N")
FACETS = {f"{domain}{n}" for domain in DOMAINS for n in range(1, 7)}
DATA = Path(__file__).resolve().parents[3] / "datasets" / "original"


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str = Field(pattern=r"^neo(120|300)-[NEOAC][1-6]-[0-9]{2}$")
    wording: str = Field(min_length=1)
    language: Literal["en"]
    domain: Literal["O", "C", "E", "A", "N"]
    facet: str
    direction: Literal[-1, 1]
    translation_status: Literal["original"]
    calibration_status: Literal["unavailable"]

    @model_validator(mode="after")
    def verify_facet(self) -> "Item":
        if self.facet not in FACETS or self.facet[0] != self.domain or self.id.split("-")[1] != self.facet:
            raise ValueError("Facet does not match item and domain")
        return self


class Instrument(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    instrument: str = Field(pattern=r"^ipip-neo-(120|300)$")
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    name: str
    framework: Literal["big-five"]
    source: str
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    license: Literal["public-domain"]
    response_scale: tuple[str, str, str, str, str]
    missing_policy: Literal["complete-only-v1"]
    order: Literal["persona-domain-interleave-v1"]
    facets: dict[str, str]
    items: tuple[Item, ...]

    @model_validator(mode="after")
    def verify_bank(self) -> "Instrument":
        count = int(self.instrument.rsplit("-", 1)[1])
        if Counter(item.facet for item in self.items) != dict.fromkeys(FACETS, count // 30):
            raise ValueError("Invalid facet coverage")
        if set(self.facets) != FACETS or len({item.id for item in self.items}) != count:
            raise ValueError("Invalid facet labels or duplicate IDs")
        if any(not item.id.startswith(f"neo{count}-") for item in self.items):
            raise ValueError("Item belongs to a different form")
        return self


@lru_cache(maxsize=1)
def registry() -> dict[tuple[str, str], tuple[Instrument, str]]:
    banks = {}
    manifest = json.loads((DATA / "manifest.json").read_bytes())
    for relative, digest in manifest.items():
        name = Path(relative).name
        content = (DATA / name).read_bytes()
        if hashlib.sha256(content).hexdigest() != digest:
            raise RuntimeError(f"Instrument integrity check failed: {name}")
        bank = Instrument.model_validate_json(content)
        key = (bank.instrument, bank.version)
        if key in banks or name != f"{bank.instrument}.{bank.version}.json":
            raise RuntimeError(f"Invalid instrument registration: {name}")
        banks[key] = bank, digest
    if not banks:
        raise RuntimeError("Instrument registry is empty")
    return banks
