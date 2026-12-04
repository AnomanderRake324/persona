"""Research-only multidomain CAT with deterministic content and exposure constraints."""

import json
from collections import Counter
from dataclasses import asdict, dataclass, field
from math import isfinite
from pathlib import Path

from .irt import GRID, Calibration, ItemParameters, information, moments, posterior

DOMAINS = "OCEAN"
CAT_VERSION = "independent-domain-cat-v1"


@dataclass(frozen=True)
class Policy:
    min_per_domain: int = 6
    max_items: int = 60
    target_sd: float = 0.48
    facet_minimum: int = 1
    exposure_limit: int | None = None

    def __post_init__(self):
        if (
            not 0 <= self.facet_minimum <= self.min_per_domain
            or self.min_per_domain * 5 > self.max_items
            or not 0 < self.target_sd < 1
            or (self.exposure_limit is not None and self.exposure_limit < 1)
        ):
            raise ValueError("Invalid CAT policy")


@dataclass
class Session:
    calibration: Calibration
    policy: Policy = field(default_factory=Policy)
    initial_exposure: dict[str, int] = field(default_factory=dict)
    trace: list[dict] = field(default_factory=list)

    def __post_init__(self):
        self.bank = {item.id: item for item in self.calibration.items}
        if any(
            key not in self.bank or type(count) is not int or count < 0
            for key, count in self.initial_exposure.items()
        ):
            raise ValueError("Invalid exposure counts")
        self.facets = tuple(f"{d}{i}" for d in DOMAINS for i in range(1, 7))
        if set(self.facets) - {item.facet for item in self.bank.values()}:
            raise ValueError("All thirty facets are required")
        self.exposure = Counter(self.initial_exposure)
        self.weights = {d: posterior([], []) for d in DOMAINS}
        self.by_domain: dict[str, list[tuple[ItemParameters, int]]] = {d: [] for d in DOMAINS}
        self.by_facet: Counter[str] = Counter()
        self.seen: set[str] = set()
        self.info = {item.id: information(item, GRID) for item in self.bank.values()}

    def next(self):
        summaries = {d: moments(w) for d, w in self.weights.items()}
        coverage = all(self.by_facet[facet] >= self.policy.facet_minimum for facet in self.facets)
        if coverage and all(
            len(self.by_domain[d]) >= self.policy.min_per_domain and summaries[d][1] <= self.policy.target_sd
            for d in DOMAINS
        ):
            return None, "precision_reached"
        if len(self.trace) >= self.policy.max_items:
            return None, "maximum_length"
        available = [
            item
            for item in self.bank.values()
            if item.id not in self.seen
            and (self.policy.exposure_limit is None or self.exposure[item.id] < self.policy.exposure_limit)
        ]
        if not available:
            return None, "pool_exhausted"
        deficits = [item for item in available if self.by_facet[item.facet] < self.policy.facet_minimum]
        if deficits:
            available = deficits
        under_minimum = [
            item for item in available if len(self.by_domain[item.domain]) < self.policy.min_per_domain
        ]
        if under_minimum:
            available = under_minimum
        priority_domain = max(
            sorted({item.domain for item in available}),
            key=lambda d: (summaries[d][1], -len(self.by_domain[d])),
        )
        candidates = [
            (float(self.weights[item.domain] @ self.info[item.id]), item.id)
            for item in available
            if item.domain == priority_domain
        ]
        expected, item_id = min(candidates, key=lambda row: (-row[0], self.exposure[row[1]], row[1]))
        return {
            "item": item_id,
            "expected_information": expected,
            "prior_sd": summaries[priority_domain][1],
        }, None

    def submit(self, item_id: str, rating: int):
        selected, _ = self.next()
        if selected is None or selected["item"] != item_id:
            raise ValueError("Response does not match the current selected item")
        item = self.bank[item_id]
        observed = [*self.by_domain[item.domain], (item, rating)]
        weights = posterior([i for i, _ in observed], [r for _, r in observed])
        self.by_domain[item.domain] = observed
        self.weights[item.domain] = weights
        self.seen.add(item_id)
        self.exposure[item_id] += 1
        self.by_facet[item.facet] += 1
        mean, sd = moments(weights)
        self.trace.append({**selected, "rating": rating, "posterior_mean": mean, "posterior_sd": sd})

    def save(self, path: Path):
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(
                {
                    "version": CAT_VERSION,
                    "calibration": asdict(self.calibration),
                    "policy": asdict(self.policy),
                    "initial_exposure": self.initial_exposure,
                    "trace": self.trace,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        temporary.replace(path)

    @classmethod
    def restore(cls, path: Path) -> "Session":
        from .irt import ItemParameters

        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved["version"] != CAT_VERSION:
            raise ValueError("Incompatible CAT version")
        bank = saved["calibration"]
        items = tuple(
            ItemParameters(**{**item, "thresholds": tuple(item["thresholds"])}) for item in bank.pop("items")
        )
        session = cls(
            Calibration(**bank, items=items),
            Policy(**saved["policy"]),
            saved["initial_exposure"],
        )
        for row in saved["trace"]:
            session.submit(row["item"], row["rating"])
            for key in [
                "expected_information",
                "prior_sd",
                "posterior_mean",
                "posterior_sd",
            ]:
                if not isfinite(row[key]) or abs(session.trace[-1][key] - row[key]) > 1e-10:
                    raise ValueError("CAT trace does not reproduce")
        return session
