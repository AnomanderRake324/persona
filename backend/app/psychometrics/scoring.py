"""Fixed-form IPIP scoring. No storage, network, normative data, or model calls."""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from .instrument import DOMAINS, Instrument, Item

SCORING_VERSION = "ipip-pomp-v1"


@dataclass(frozen=True)
class ScaleScore:
    raw_score: int | None
    normalized_scale_score: float | None
    answered: int
    total: int
    raw_minimum: int
    raw_maximum: int


def validated_answers(bank: Instrument, pairs: Iterable[tuple[str, int]]) -> dict[str, int]:
    known = {item.id for item in bank.items}
    answers = {}
    for item_id, value in pairs:
        if not isinstance(item_id, str) or item_id not in known:
            raise ValueError("Unknown item")
        if item_id in answers:
            raise ValueError("Duplicate item")
        if type(value) is not int or value not in range(1, 6):
            raise ValueError("Response must be an integer from 1 to 5")
        answers[item_id] = value
    return answers


def keyed(item: Item, value: int) -> int:
    return value if item.direction == 1 else 6 - value


def scale(items: Sequence[Item], answers: dict[str, int]) -> ScaleScore:
    values = [keyed(item, answers[item.id]) for item in items if item.id in answers]
    count = len(items)
    if len(values) < count:
        return ScaleScore(None, None, len(values), count, count, count * 5)
    raw = sum(values)
    return ScaleScore(raw, round(100 * (raw - count) / (4 * count), 4), count, count, count, count * 5)


@dataclass(frozen=True)
class Result:
    instrument: str
    instrument_version: str
    scoring_version: str
    missing_policy: str
    answered: int
    total: int
    complete: bool
    domains: dict[str, ScaleScore]
    facets: dict[str, ScaleScore]
    standardized_scores: None = None
    population_percentiles: None = None
    measurement_uncertainty: None = None


def score(bank: Instrument, pairs: Iterable[tuple[str, int]]) -> Result:
    answers = validated_answers(bank, pairs)
    facets: dict[str, list[Item]] = defaultdict(list)
    domains: dict[str, list[Item]] = defaultdict(list)
    for item in bank.items:
        facets[item.facet].append(item)
        domains[item.domain].append(item)
    return Result(
        bank.instrument,
        bank.version,
        SCORING_VERSION,
        bank.missing_policy,
        len(answers),
        len(bank.items),
        len(answers) == len(bank.items),
        {name: scale(domains[name], answers) for name in DOMAINS},
        {name: scale(facets[name], answers) for name in sorted(facets)},
    )
