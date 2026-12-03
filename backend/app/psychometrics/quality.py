"""Descriptive response process signals. Thresholds are product heuristics."""

from collections import Counter, defaultdict
from itertools import groupby
from statistics import median

from .instrument import Instrument
from .scoring import keyed

QUALITY_VERSION = "descriptive-v1"


def describe_quality(bank: Instrument, answers: dict[str, int], timings: dict[str, int]) -> dict:
    ordered = [answers.get(item.id) for item in bank.items]
    counts = Counter(value for value in ordered if value is not None)
    n = counts.total()
    long_run = max((len(list(run)) for value, run in groupby(ordered) if value is not None), default=0)
    missing_run = max((len(list(run)) for value, run in groupby(ordered) if value is None), default=0)
    frequency = max(counts.values(), default=0) / max(n, 1)
    alternating = 0
    longest_alternating = 0
    for left, middle, right in zip(ordered, ordered[1:], ordered[2:], strict=False):
        alternating = (
            alternating + 1 if left is not None and middle is not None and left == right != middle else 0
        )
        longest_alternating = max(longest_alternating, alternating + 2 if alternating else 0)

    poles: dict[str, dict[int, list[int]]] = defaultdict(lambda: {1: [], -1: []})
    for item in bank.items:
        if item.id in answers:
            poles[item.facet][item.direction].append(keyed(item, answers[item.id]))
    discrepancies = [
        facet
        for facet, groups in sorted(poles.items())
        if groups[1] and groups[-1] and abs(median(groups[1]) - median(groups[-1])) >= 3
    ]
    observed = [ms for item_id, ms in timings.items() if item_id in answers]
    fast_share = sum(ms < 600 for ms in observed) / len(observed) if observed else None
    flags = []
    if n >= 20 and frequency >= 0.85:
        flags.append("dominant_option")
    if long_run >= 15:
        flags.append("long_string")
    if missing_run >= 5:
        flags.append("missing_run")
    if longest_alternating >= 16:
        flags.append("alternating_pattern")
    if len(observed) >= 20 and fast_share is not None and fast_share >= 0.5:
        flags.append("short_recorded_intervals")
    if len(discrepancies) >= 3:
        flags.append("keyed_facet_disagreement")
    return {
        "version": QUALITY_VERSION,
        "flags": flags,
        "answered": n,
        "missing": len(ordered) - n,
        "longest_missing_run": missing_run,
        "longest_same_option_run": long_run,
        "longest_alternating_run": longest_alternating,
        "dominant_option_share": round(frequency, 4),
        "timed_responses": len(observed),
        "median_recorded_ms": median(observed) if observed else None,
        "keyed_facet_disagreements": discrepancies,
    }
