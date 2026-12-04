"""Research-only adaptive utilities and resumable paired strategy comparisons."""

import argparse
import time
from collections import Counter
from pathlib import Path

import numpy as np

from .adaptive_core import STRATEGIES, Pool, generate_rows, legacy
from .cat import Policy
from .empirical import (
    CONFIG,
    RESULTS,
    atomic_json,
    load_json,
    read_calibration,
    read_input,
)
from .irt import file_digest
from .simulation import synthetic_bank


def outcome(pool, rows, strategy, policy, rng, length):
    exposure = Counter()
    delta, covered, lengths, content, reasons = [], [], [], [], Counter()
    start = time.perf_counter()
    for ratings, reference in rows:
        selected, weights, stop, _ = (
            legacy(pool, ratings, policy, exposure)
            if strategy == "persona"
            else pool.play(ratings, strategy, policy, rng, exposure, length)
        )
        values = pool.estimates(weights)
        delta.extend(values[:, 0] - reference)
        covered.extend((values[:, 2] <= reference) & (reference <= values[:, 3]))
        lengths.append(len(selected))
        content.append(len({pool.items[i].facet for i in selected}) / len(pool.facets))
        reasons[stop] += 1
    error = np.asarray(delta)
    return {
        "rmse": float(np.sqrt(np.mean(error**2))),
        "mae": float(np.abs(error).mean()),
        "bias": float(error.mean()),
        "interval_inclusion": float(np.mean(covered)),
        "lengths": lengths,
        "mean_length": float(np.mean(lengths)),
        "mean_facet_coverage": float(np.mean(content)),
        "stopping": dict(reasons),
        "maximum_item_exposure": max(exposure.values()) / len(rows),
        "item_counts": dict(exposure),
        "runtime_seconds": time.perf_counter() - start,
    }


def means(sessions):
    output = {}
    for strategy in STRATEGIES:
        rows = [session[strategy] for session in sessions]
        names = (
            "rmse",
            "mae",
            "bias",
            "interval_inclusion",
            "mean_length",
            "mean_facet_coverage",
            "maximum_item_exposure",
            "runtime_seconds",
        )
        stats = {name: float(np.mean([row[name] for row in rows])) for name in names}
        stats["stopping"] = dict(sum((Counter(row["stopping"]) for row in rows), Counter()))
        stats["length_distribution"] = dict(Counter(n for row in rows for n in row["lengths"]))
        rng = np.random.default_rng(298)
        values = np.array([row["rmse"] for row in rows])
        stats["seed_bootstrap_rmse_interval"] = np.quantile(
            rng.choice(values, (1000, len(values))).mean(axis=1), [0.025, 0.975]
        ).tolist()
        output[strategy] = stats
    return output


def run(kind, csv, output):
    configuration = CONFIG / "v02-protocol.json"
    protocol = load_json(configuration)
    candidates = None
    if kind == "empirical":
        _bank, frames, split, _ = read_input(csv)
        items = [item for domain in "OCEAN" for item in read_calibration(RESULTS / f"grm-{domain}.json", csv)]
        pool = Pool(items)
        x = np.column_stack([frames[item.id][split["held_out"]] for item in pool.items])
        candidates = x[np.isfinite(x).all(axis=1)].astype(int)
    count = protocol["replays_per_seed"]
    policy = Policy(
        max_items=5 * protocol["adaptive_maximum_per_domain"],
        target_sd=protocol["target_posterior_sd"],
        exposure_limit=max(2, int(count * 0.85)),
    )
    header = {
        "kind": kind,
        "configuration_sha256": file_digest(configuration),
        "per_seed": count,
        "reference": "generating theta" if kind == "synthetic" else "held-out full-bank EAP point estimate",
        "dataset_sha256": file_digest(csv) if csv else None,
        "calibration_digests": {d: file_digest(RESULTS / f"grm-{d}.json") for d in "OCEAN"} if csv else None,
    }
    record = load_json(output) if output.exists() else {**header, "seeds": {}}
    if any(record[key] != value for key, value in header.items()):
        raise ValueError("Existing checkpoint has different configuration or source data")
    for seed in protocol["adaptive_seeds"]:
        key = str(seed)
        if key in record["seeds"]:
            continue
        rng = np.random.default_rng(seed)
        if candidates is None:
            pool = Pool(synthetic_bank(seed).items)
            rows = list(generate_rows(pool, rng, count))
        else:
            data = candidates[rng.choice(len(candidates), count, replace=False)]
            rows = [
                (
                    ratings,
                    pool.estimates(pool.play(ratings, "full", policy, rng, Counter(), 8)[1])[:, 0],
                )
                for ratings in data
            ]
        record["seeds"][key] = {
            strategy: outcome(
                pool,
                rows,
                strategy,
                policy,
                np.random.default_rng(seed),
                protocol["short_items_per_domain"],
            )
            for strategy in STRATEGIES
        }
        atomic_json(output, record)
        print(kind, key, flush=True)
    record["summary"] = means(list(record["seeds"].values()))
    atomic_json(output, record)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=["synthetic", "empirical"], required=True)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if (args.kind == "empirical") != (args.csv is not None):
        parser.error("Archive replay requires --csv")
    run(args.kind, args.csv, args.out)
