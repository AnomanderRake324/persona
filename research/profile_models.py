"""Gaussian hierarchy sensitivity analysis and descriptive profile discovery."""

import argparse
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.linalg import cholesky
from scipy.optimize import minimize
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.mixture import GaussianMixture

from .empirical import RESULTS, atomic_json, read_input
from .irt import file_digest

DOMAINS = "OCEAN"


def features(csv):
    bank, frames, indices, config = read_input(csv)
    facets = [f"{d}{j}" for d in DOMAINS for j in range(1, 7)]
    values = np.column_stack(
        [
            np.mean(
                [frames[i.id] for i in bank.items if i.facet == facet and i.id in frames],
                axis=0,
            )
            for facet in facets
        ]
    )
    populations = [values[idx][np.isfinite(values[idx]).all(axis=1)] for idx in indices.values()]
    mean = populations[0].mean(axis=0)
    sd = populations[0].std(axis=0)
    return [(x - mean) / sd for x in populations], config


def gaussian_loss(covariance, values):
    n, size = values.shape
    return float(
        (
            size * np.log(2 * np.pi)
            + np.linalg.slogdet(covariance)[1]
            + np.trace(np.linalg.solve(covariance, values.T @ values / n))
        )
        / 2
    )


def hierarchical(data):
    train, validation, test = data
    n, f = train.shape
    scatter = train.T @ train / n
    facet_to_domain = np.repeat(np.arange(5), 6)
    row = np.arange(f)
    lower = np.tril_indices(5, k=-1)
    results = {}
    for mode in ("independent_facets", "independent_domains", "correlated_domains"):
        start = perf_counter()

        def covariance(pars, mode=mode):
            errors = np.diag(np.exp(pars[:f]))
            if mode == "independent_facets":
                return errors
            pattern = np.zeros((f, 5))
            pattern[row, facet_to_domain] = pars[f : 2 * f]
            corr = np.eye(5)
            if mode == "correlated_domains":
                dev = np.eye(5)
                dev[lower] = pars[2 * f :]
                sigma = dev @ dev.T
                sd = np.sqrt(np.diag(sigma))
                corr = sigma / sd[:, None] / sd[None, :]
            return errors + pattern @ corr @ pattern.T

        def cost(pars):
            mat = covariance(pars)
            return np.linalg.slogdet(mat)[1] + np.trace(np.linalg.solve(mat, scatter))

        if mode == "independent_facets":
            pars = np.zeros(f)
            success = True
        else:
            corr = mode == "correlated_domains"
            try:
                empirical = np.corrcoef(train.reshape(n, 5, 6).mean(axis=-1).T)
                initial = cholesky(empirical, lower=True)
                initial /= np.diag(initial)[:, None]
            except np.linalg.LinAlgError:
                initial = np.eye(5)
            pars = np.r_[np.full(f, -0.4), np.full(f, 0.6), initial[lower] if corr else []]
            bounds = [(-5, 2)] * f + [(0.01, 2)] * f + ([(-2, 2)] * len(lower[0]) if corr else [])
            fit = minimize(cost, pars, bounds=bounds, method="L-BFGS-B", options={"maxiter": 220})
            pars, success = fit.x, bool(fit.success)
        cov = covariance(pars)
        results[mode] = {
            "converged": success,
            "parameters_excluding_means": len(pars),
            "validation_nll_per_record": gaussian_loss(cov, validation),
            "held_out_nll_per_record": gaussian_loss(cov, test),
            "runtime_seconds": perf_counter() - start,
        }
    return results


def profile_discovery(data, seed):
    train, validation, test = (x.reshape(len(x), 5, 6).mean(axis=2) for x in data)
    rng = np.random.default_rng(seed)
    results = {}
    baseline = GaussianMixture(n_components=1, random_state=seed, reg_covar=0.0001).fit(train)
    results["continuous_gaussian"] = {
        "validation_log_likelihood": float(baseline.score(validation)),
        "held_out_log_likelihood": float(baseline.score(test)),
    }
    for method, covariance in (("gmm", "full"), ("latent_profile", "diag")):
        start = perf_counter()
        candidates = [
            GaussianMixture(
                n_components=k,
                covariance_type=covariance,
                n_init=3,
                reg_covar=0.0001,
                random_state=seed,
            ).fit(train)
            for k in range(2, 7)
        ]
        fitted = max([baseline, *candidates], key=lambda fit: fit.score(validation))
        predicted = fitted.predict(test)
        bootstrap = []
        for draw in range(12):
            sample = train[rng.integers(0, len(train), len(train))]
            replica = GaussianMixture(
                n_components=fitted.n_components,
                covariance_type=fitted.covariance_type,
                random_state=seed + draw,
                reg_covar=0.0001,
            ).fit(sample)
            bootstrap.append(adjusted_rand_score(predicted, replica.predict(test)))
        best_is_profile = fitted.n_components > 1
        max_probability = fitted.predict_proba(test).max(axis=1)
        results[method] = {
            "candidate_validation": {
                str(fit.n_components): float(fit.score(validation)) for fit in [baseline, *candidates]
            },
            "selected_components": fitted.n_components,
            "converged": bool(fitted.converged_),
            "held_out_log_likelihood": float(fitted.score(test)),
            "bootstrap_ari_quantiles": np.quantile(bootstrap, [0.025, 0.5, 0.975]).tolist(),
            "ambiguous_share": float((max_probability < 0.75).mean()) if best_is_profile else 1.0,
            "runtime_seconds": perf_counter() - start,
        }

    def wards(sample, k):
        labels = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(sample)
        centers = np.stack([sample[labels == i].mean(axis=0) for i in range(k)])
        return centers

    def label(values, centers):
        return np.argmin(((values[:, None, :] - centers[None, :, :]) ** 2).sum(axis=-1), axis=1)

    def silhouette(values, assigned):
        return float(silhouette_score(values, assigned)) if 1 < len(set(assigned)) < len(values) else -1.0

    start = perf_counter()
    centers = {k: wards(train, k) for k in range(2, 7)}
    quality = {k: silhouette(validation, label(validation, centroid)) for k, centroid in centers.items()}
    best = max(quality, key=quality.__getitem__)
    predictions = label(test, centers[best])
    stability = [
        adjusted_rand_score(
            predictions,
            label(test, wards(train[rng.integers(0, len(train), len(train))], best)),
        )
        for _ in range(12)
    ]
    results["ward"] = {
        "candidate_validation_silhouette": quality,
        "selected_clusters": best,
        "held_out_silhouette": silhouette(test, predictions),
        "held_out_log_likelihood": None,
        "bootstrap_ari_quantiles": np.quantile(stability, [0.025, 0.5, 0.975]).tolist(),
        "runtime_seconds": perf_counter() - start,
    }
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=RESULTS / "profile-models.json")
    args = parser.parse_args()
    data, config = features(args.csv)
    atomic_json(
        args.output,
        {
            "source_sha256": file_digest(args.csv),
            "sizes": [len(x) for x in data],
            "hierarchy": hierarchical(data),
            "profiles": profile_discovery(data, config["seed"]),
            "independent_cohort_replication": None,
            "personal_assignment": "unclassified",
        },
    )
