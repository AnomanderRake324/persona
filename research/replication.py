"""Separate archival administration sensitivity using frozen 120-derived profile models."""

import argparse
from pathlib import Path

import numpy as np
from sklearn.metrics import adjusted_rand_score
from sklearn.mixture import GaussianMixture

from .empirical import CONFIG, RESULTS, atomic_json, load_json, read_input
from .irt import file_digest

ARCHIVE = "4455b2d5bc289a16eee42a9136eba21e422e131a5dffbb4cac3a40dcd85845f3"
CODEBOOK = "b72ea04065dbc98c70ac69a6aa5bc58dd8896dcd33902b8d44930c58351cdb96"


def project(values, domain_indexes):
    return np.column_stack([values[:, ids].mean(axis=1) for ids in domain_indexes])


def run(csv, archive, codebook):
    if file_digest(archive) != ARCHIVE or file_digest(codebook) != CODEBOOK:
        raise ValueError("Use the recorded archival prefix and matching codebook")
    bank, cols, partitions, protocol = read_input(csv)
    mapping = load_json(CONFIG / "johnson-overlap.json")["matches"]
    fits = load_json(RESULTS / "profile-models.json")["profiles"]
    if set(mapping) != set(cols):
        raise ValueError("Both cohorts must use the same exact-mapped items")
    ordered = [i for i in bank.items if i.id in mapping]
    facets = [
        [j for j, item in enumerate(ordered) if item.facet == f"{d}{n}"] for d in "OCEAN" for n in range(1, 7)
    ]
    primary = np.column_stack([cols[i.id][partitions["calibration"]] for i in ordered])
    primary = primary[np.isfinite(primary).all(axis=1)]
    other = []
    for row in archive.read_bytes().splitlines()[:-1]:
        if len(row) != 333:
            raise ValueError("Codebook record width mismatch")
        age = row[7:9].strip()
        if not age.isdigit() or not 18 <= int(age) <= 90:
            continue
        # The DAT300 codebook specifies pre-keyed values and one-based columns I1=34, I300=333.
        response = [row[32 + mapping[item.id]["archive_300_position"]] - 48 for item in ordered]
        if all(1 <= x <= 5 for x in response):
            other.append(response)
    a = project(primary, facets)
    b = project(np.asarray(other), facets)
    center = a.mean(axis=0)
    scale = a.std(axis=0)
    x = ((a - center) / scale).reshape(len(a), 5, 6).mean(axis=2)
    y = ((b - center) / scale).reshape(len(b), 5, 6).mean(axis=2)
    seed = protocol["seed"]
    perm = np.random.default_rng(seed).permutation(len(y))
    y_train, y_test = np.split(y[perm], [int(len(y) * 0.55)])
    output = {}
    for name, cov in (
        ("continuous_gaussian", "full"),
        ("gmm", "full"),
        ("latent_profile", "diag"),
    ):
        k = fits[name].get("selected_components", 1)
        if k == 1:
            cov = "full"
        first = GaussianMixture(
            n_components=k,
            covariance_type=cov,
            random_state=seed,
            n_init=3,
            reg_covar=0.0001,
        ).fit(x)
        second = GaussianMixture(
            n_components=k,
            covariance_type=cov,
            random_state=seed,
            n_init=3,
            reg_covar=0.0001,
        ).fit(y_train)
        first_labels = first.predict(y_test)
        output[name] = {
            "components_frozen_on_primary_validation": int(k),
            "cross_administration_held_out_log_likelihood": float(first.score(y_test)),
            "local_refit_held_out_log_likelihood": float(second.score(y_test)),
            "partition_adjusted_rand": float(adjusted_rand_score(first_labels, second.predict(y_test)))
            if k > 1
            else None,
            "ambiguous_share": float((first.predict_proba(y_test).max(axis=1) < 0.75).mean())
            if k > 1
            else 1.0,
        }
    return {
        "source_sha256": ARCHIVE,
        "provenance": "separate original English 300-item archival administration",
        "participant_disjointness": "unknown",
        "common_items": len(ordered),
        "complete_primary_fit": len(x),
        "complete_replication_fit": len(y_train),
        "complete_replication_evaluation": len(y_test),
        "models": output,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", required=True, type=Path)
    parser.add_argument("--prefix", required=True, type=Path)
    parser.add_argument("--codebook", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=RESULTS / "external-archival-profiles.json")
    args = parser.parse_args()
    atomic_json(args.out, run(args.csv, args.prefix, args.codebook))
