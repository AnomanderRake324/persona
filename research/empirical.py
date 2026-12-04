"""Reproducible archival GRM development. Outputs contain parameters and aggregates."""

import argparse
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import logsumexp

from app.psychometrics.instrument import registry
from app.psychometrics.reliability import alpha

from .irt import (
    GRID,
    LOG_PRIOR,
    Calibration,
    ItemParameters,
    file_digest,
    log_curves,
    test_information,
)

CONFIG = Path(__file__).with_name("config")
RESULTS = Path(__file__).with_name("results") / "v02"


def atomic_json(path, value):
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_bytes((json.dumps(value, indent=2, allow_nan=False) + "\n").encode())
    temp.replace(path)


def load_json(path):
    import json

    return json.loads(path.read_bytes())


def partitions(n, protocol):
    indices = np.random.default_rng(protocol["seed"]).permutation(n)
    train = int(n * protocol["calibration_fraction"])
    validation = train + int(n * protocol["validation_fraction"])
    return {
        "calibration": indices[:train],
        "validation": indices[train:validation],
        "held_out": indices[validation:],
    }


def read_input(csv):
    data = pd.read_csv(csv)
    protocol = load_json(CONFIG / "v02-protocol.json")
    mapping = load_json(CONFIG / "johnson-prefix.json")["column_map"]
    bank, _ = registry()[("ipip-neo-120", "1.0.0")]
    frames = {}
    for item in bank.items:
        if item.id in mapping:
            responses = pd.to_numeric(data[mapping[item.id]], errors="coerce").to_numpy(float)
            responses = np.where(np.isin(responses, np.arange(1, 6)), responses, np.nan)
            frames[item.id] = responses if item.direction == 1 else 6 - responses
    return bank, frames, partitions(len(data), protocol), protocol


def domain_matrix(frames, ids, indices):
    values = np.column_stack([frames[key][indices] for key in ids])
    return values[np.isfinite(values).all(axis=1)].astype(np.int8)


def posterior_matrix(items, values):
    logp = np.stack([log_curves(item, GRID) for item in items])
    joint = np.broadcast_to(LOG_PRIOR, (len(values), len(GRID))).copy()
    for j, probabilities in enumerate(logp):
        joint += probabilities.T[values[:, j] - 1]
    ll = logsumexp(joint, axis=1)
    return np.exp(joint - ll[:, None]), ll, np.exp(logp)


def assess(items, x, category_reference):
    mass, ll, curves = posterior_matrix(items, x)
    means = mass @ GRID
    variances = mass @ (GRID**2) - means**2
    expected_grids = curves @ np.arange(1, 6)
    residuals = x - mass @ expected_grids.T
    corr = np.corrcoef(residuals.T)
    pair = corr[np.triu_indices(len(items), 1)]
    observed = np.stack([(x == k).mean(axis=0) for k in range(1, 6)], axis=1)
    expected = np.einsum("g,mgc->mc", np.exp(LOG_PRIOR), curves)
    independent = np.take_along_axis(category_reference, (x - 1).T, axis=1)
    return {
        "n": len(x),
        "mean_log_likelihood": float(ll.mean()),
        "mean_independent_log_likelihood": float(np.log(independent).sum(axis=0).mean()),
        "alpha": alpha(x),
        "model_based_eap_reliability": float(1 - variances.mean()),
        "median_posterior_sd": float(np.median(np.sqrt(np.maximum(0, variances)))),
        "q3_median": float(np.median(pair)),
        "q3_max_absolute": float(np.max(np.abs(pair))),
        "category_mean_absolute_discrepancy": float(np.abs(observed - expected).mean()),
    }


def read_calibration(path, csv):
    record = load_json(path)
    if record["source_sha256"] != file_digest(csv) or not record["convergence"]["converged"]:
        raise ValueError("Calibration does not match this input or did not converge")
    return [ItemParameters(**{**item, "thresholds": tuple(item["thresholds"])}) for item in record["items"]]


def run(csv, out):
    from .irt import calibrate

    bank, frames, split, protocol = read_input(csv)
    source = file_digest(csv)
    configuration = file_digest(CONFIG / "v02-protocol.json")
    for domain in "OCEAN":
        path = out / f"grm-{domain}.json"
        if path.exists():
            cached = load_json(path)
            if cached["source_sha256"] == source and cached["configuration_sha256"] == configuration:
                print(domain, "checkpoint", flush=True)
                continue
        keys = [(item.id, item.facet) for item in bank.items if item.domain == domain and item.id in frames]
        groups = {name: domain_matrix(frames, [i for i, _ in keys], index) for name, index in split.items()}
        train = groups["calibration"][: protocol["max_calibration_rows"]]
        items, convergence = calibrate(
            train,
            keys,
            max_iter=protocol["max_em_iterations"],
            tol=protocol["em_tolerance"],
        )
        categories = np.stack([(train == k).sum(axis=0) + 1 for k in range(1, 6)], axis=1) / (len(train) + 5)
        points = np.arange(-3, 3.1, 0.5)
        errors = 1 / np.sqrt(test_information(items, points))
        artifact = {
            **asdict(
                Calibration(
                    f"johnson-prefix-{domain.lower()}-v02",
                    "empirical-research",
                    source,
                    tuple(items),
                )
            ),
            "configuration_sha256": configuration,
            "scope": "23 exact-mapped items; archival position 58 excluded"
            if domain == "O"
            else "24 exact-mapped items",
            "partition_sizes_before_filter": {k: len(v) for k, v in split.items()},
            "fit_n": len(train),
            "convergence": convergence,
            "diagnostics": {name: assess(items, x, categories) for name, x in groups.items()},
            "test_information": [
                {"theta": float(t), "conditional_se": float(e)} for t, e in zip(points, errors, strict=True)
            ],
        }
        atomic_json(path, artifact)
        print(
            domain,
            convergence["converged"],
            artifact["diagnostics"]["held_out"],
            flush=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=RESULTS)
    args = parser.parse_args()
    run(args.csv, args.out)
