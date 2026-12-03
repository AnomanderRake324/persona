"""Seeded synthetic GRM recovery and fixed-versus-adaptive comparisons."""

import argparse
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

import numpy as np
import scipy

from .cat import DOMAINS, Policy, Session
from .irt import Calibration, ItemParameters, calibrate, curves, moments, posterior


def synthetic_bank(seed: int) -> Calibration:
    rng = np.random.default_rng(seed)
    items = []
    for domain in DOMAINS:
        for facet in range(1, 7):
            for number in range(4):
                item_id = f"synthetic-{domain}{facet}-{number}"
                a = rng.uniform(0.7, 2.25)
                b = np.asarray([-1.5, -0.45, 0.45, 1.5]) * rng.uniform(0.75, 1.25) + rng.normal(0, 0.42)
                items.append(ItemParameters(item_id, f"{domain}{facet}", float(a), tuple(b)))
    canonical = json.dumps([asdict(item) for item in items], sort_keys=True).encode()
    return Calibration(f"synthetic-seed-{seed}", "synthetic", sha256(canonical).hexdigest(), tuple(items))


def simulate(seed: int, n_recovery: int, n_cat: int):
    rng = np.random.default_rng(seed)
    bank = synthetic_bank(seed)
    items = list(bank.items)
    recovery_items = items[:8]
    recovery_theta = rng.normal(size=n_recovery)
    recovery = np.asarray(
        [[rng.choice(5, p=p / p.sum()) + 1 for p in curves(item, recovery_theta)] for item in recovery_items]
    ).T
    fits, optimizer = calibrate(recovery, [(i.id, i.facet) for i in recovery_items], max_iter=120)
    a_delta = np.array(
        [
            actual.discrimination - estimate.discrimination
            for actual, estimate in zip(recovery_items, fits, strict=True)
        ]
    )
    b_delta = np.array(
        [
            np.subtract(actual.thresholds, estimate.thresholds)
            for actual, estimate in zip(recovery_items, fits, strict=True)
        ]
    )
    exposure: dict[str, int] = {}
    cat_error, fixed_error, matched_error, lengths = [], [], [], []
    stops: dict[str, int] = {}
    coverage_counts = []
    policy = Policy(exposure_limit=max(3, int(0.55 * n_cat)))
    for _ in range(n_cat):
        truth = {domain: float(rng.normal()) for domain in DOMAINS}
        y = {}
        for item in items:
            p = curves(item, truth[item.domain])
            y[item.id] = int(rng.choice(5, p=p / p.sum()) + 1)
        adaptive = Session(bank, policy, exposure)
        selection, reason = adaptive.next()
        while selection:
            current = selection["item"]
            adaptive.submit(current, y[current])
            selection, reason = adaptive.next()
        reason = reason or "unknown"
        stops[reason] = stops.get(reason, 0) + 1
        exposure = dict(adaptive.exposure)
        lengths.append(len(adaptive.trace))
        coverage_counts.append(sum(count >= policy.facet_minimum for count in adaptive.by_facet.values()))
        for domain in DOMAINS:
            cat_error.append(moments(adaptive.weights[domain])[0] - truth[domain])
            fixed = [item for item in items if item.domain == domain]
            fixed_error.append(moments(posterior(fixed, [y[i.id] for i in fixed]))[0] - truth[domain])
            ordered = sorted(fixed, key=lambda item: (item.id[-1], item.facet))
            matched = ordered[: len(adaptive.by_domain[domain])]
            matched_error.append(moments(posterior(matched, [y[i.id] for i in matched]))[0] - truth[domain])
    return {
        "synthetic": True,
        "seed": seed,
        "calibration": asdict(bank),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "recovery": {
            "participants": n_recovery,
            "fit": [asdict(fit) for fit in fits],
            "optimizer": optimizer,
            "discrimination_rmse": float(np.sqrt(np.mean(a_delta**2))),
            "threshold_rmse": float(np.sqrt(np.mean(b_delta**2))),
        },
        "comparison": {
            "participants": n_cat,
            "policy": asdict(policy),
            "stop_reasons": stops,
            "adaptive_mean_length": float(np.mean(lengths)),
            "fixed_length": len(items),
            "adaptive_rmse": float(np.sqrt(np.mean(np.square(cat_error)))),
            "matched_fixed_rmse": float(np.sqrt(np.mean(np.square(matched_error)))),
            "full_fixed_rmse": float(np.sqrt(np.mean(np.square(fixed_error)))),
            "all_facets_covered": sum(n == 30 for n in coverage_counts),
            "maximum_exposure": max(exposure.values()),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=718)
    parser.add_argument("--recovery-n", type=int, default=1600)
    parser.add_argument("--cat-n", type=int, default=150)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.recovery_n < 100 or args.cat_n < 5:
        parser.error("Require at least 100 recovery samples and 5 CAT samples")
    result = simulate(args.seed, args.recovery_n, args.cat_n)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "recovery": {
                    key: value for key, value in result["recovery"].items() if key not in ("fit", "optimizer")
                },
                "optimizer": {
                    key: value
                    for key, value in result["recovery"]["optimizer"].items()
                    if key != "log_likelihood"
                },
                "comparison": result["comparison"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
