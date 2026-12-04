"""Cohort validation CLI. See docs/RESEARCH_PROTOCOL.md before use."""

import argparse
import json
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import chi2
from sklearn.decomposition import FactorAnalysis
from statsmodels.miscmodels.ordinal_model import OrderedModel

from app.psychometrics.instrument import registry
from app.psychometrics.reliability import (
    alpha,
    bootstrap,
    corrected_item_total,
    omega,
    split_half,
    test_retest,
)

from .irt import file_digest


def ingest(path, bank, column_map, domains="OCEAN"):
    frame = pd.read_csv(path)
    selected = [item for item in bank.items if item.domain in domains]
    keys = {item.id for item in selected}
    if column_map and keys.difference(column_map):
        raise ValueError("A source position is required for each selected item")
    mapping = {item.id: column_map[item.id] if column_map else item.id for item in selected}
    if not selected or len(set(mapping.values())) != len(mapping):
        raise ValueError("A one-to-one codebook mapping for selected original items is required")
    if set(mapping.values()) - set(frame.columns):
        raise ValueError("Input data lack mapped items")
    ratings = frame[list(mapping.values())].rename(columns={value: key for key, value in mapping.items()})
    numeric = ratings.apply(pd.to_numeric, errors="coerce")
    valid = numeric.isin([1, 2, 3, 4, 5]).all(axis=1)
    matrix = numeric.loc[valid].astype(int)
    for item in selected:
        if item.direction == -1:
            matrix[item.id] = 6 - matrix[item.id]
    return (
        matrix,
        frame.loc[valid],
        {
            "rows_read": len(frame),
            "valid_complete_rows": len(matrix),
            "excluded_rows": int((~valid).sum()),
            "dataset_sha256": file_digest(path),
        },
    )


def efa(x, n_factors, seed):
    fit = FactorAnalysis(
        n_components=n_factors,
        rotation="varimax" if n_factors > 1 else None,
        random_state=seed,
        svd_method="lapack",
    ).fit(x)
    centered = (x - x.mean(axis=0)) / x.std(axis=0, ddof=1)
    return {
        "loadings": fit.components_.T.tolist(),
        "noise_variance": fit.noise_variance_.tolist(),
        "correlation_eigenvalues": np.linalg.eigvalsh(np.cov(centered.T))[::-1].tolist(),
        "iterations": int(fit.n_iter_),
    }


def gaussian_cfa(groups, mode="configural"):
    """One-factor continuous-response CFA, factor variance fixed at one in each group."""
    stats = [(len(x), x.mean(axis=0), np.cov(x.T, bias=True)) for x in groups]
    g, p = len(stats), len(stats[0][1])
    if p < 3 or any(n <= p or (np.linalg.eigvalsh(cov) <= 0).any() for n, _, cov in stats):
        raise ValueError("CFA requires non-singular complete group data")
    loading_count = g if mode == "configural" else 1
    intercept_count = 1 if mode == "scalar" else g
    means_count = g - 1 if mode == "scalar" else 0
    params = np.r_[
        np.tile(0.5, p * loading_count),
        np.zeros(g * p),
        np.concatenate([group[1] for group in stats[:intercept_count]]),
        np.zeros(means_count),
    ]
    bounds = [(-4, 4)] * (p * loading_count)
    for start in range(loading_count):
        bounds[start * p] = (0.001, 4)
    bounds += [(-8, 4)] * (g * p) + [(None, None)] * (p * intercept_count + means_count)

    def unpack(v):
        a = p * loading_count
        b = a + g * p
        loads = v[:a].reshape(loading_count, p)
        residual = np.exp(v[a:b].reshape(g, p))
        means = v[b : b + p * intercept_count].reshape(intercept_count, p)
        factors = np.r_[0, v[b + p * intercept_count :]] if means_count else np.zeros(g)
        return loads, residual, means, factors

    def objective(v):
        loads, residual, means, factors = unpack(v)
        value = 0.0
        for i, (n, observed_mean, observed_cov) in enumerate(stats):
            load = loads[min(i, loading_count - 1)]
            cov = np.outer(load, load) + np.diag(residual[i])
            diff = observed_mean - means[min(i, intercept_count - 1)] - load * factors[i]
            value += n * (
                np.linalg.slogdet(cov)[1]
                + np.trace(np.linalg.solve(cov, observed_cov + np.outer(diff, diff)))
            )
        return float(value)

    fit = minimize(objective, params, method="L-BFGS-B", bounds=bounds, options={"maxiter": 350})
    loads, residual, means, factors = unpack(fit.x)
    saturated = sum(n * (np.linalg.slogdet(cov)[1] + p) for n, _, cov in stats)
    df = g * (p * (p + 1) // 2 + p) - len(params)
    likelihood_ratio = max(0, float(fit.fun) - saturated)
    return {
        "mode": mode,
        "converged": bool(fit.success),
        "parameters": len(params),
        "minus_twice_ll_without_constant": float(fit.fun),
        "df": df,
        "likelihood_ratio": likelihood_ratio,
        "p": float(chi2.sf(likelihood_ratio, df)) if df > 0 else None,
        "loadings": loads.tolist(),
        "residual_variance": residual.tolist(),
        "intercepts": means.tolist(),
        "factor_means": factors.tolist(),
    }


def invariance(groups):
    fits = [gaussian_cfa(groups, mode) for mode in ("configural", "metric", "scalar")]
    comparisons = []
    for baseline, constrained in pairwise(fits):
        degrees = constrained["df"] - baseline["df"]
        delta = constrained["minus_twice_ll_without_constant"] - baseline["minus_twice_ll_without_constant"]
        comparisons.append(
            {
                "constraint": constrained["mode"],
                "df": degrees,
                "delta": delta,
                "p": float(chi2.sf(max(0, delta), degrees))
                if degrees > 0 and baseline["converged"] and constrained["converged"]
                else None,
            }
        )
    return {
        "estimator": "gaussian-approximation",
        "fits": fits,
        "nested_comparisons": comparisons,
    }


def item_dif(y, rest, group):
    """Ordinal logistic nested tests for uniform and nonuniform DIF in two groups."""
    if set(np.unique(group)) != {0, 1} or len(set(y)) < 3 or np.std(rest) == 0:
        raise ValueError(
            "DIF requires two groups, varying rest scores, and at least three response categories"
        )
    standardized = (rest - np.mean(rest)) / np.std(rest)
    designs = [
        standardized[:, None],
        np.column_stack((standardized, group)),
        np.column_stack((standardized, group, standardized * group)),
    ]
    fits = [OrderedModel(y, design, distr="logit").fit(method="bfgs", disp=False) for design in designs]
    converged = all(f.mle_retvals["converged"] for f in fits)
    return {
        "uniform_p": float(chi2.sf(max(0, 2 * (fits[1].llf - fits[0].llf)), 1)) if converged else None,
        "nonuniform_p": float(chi2.sf(max(0, 2 * (fits[2].llf - fits[1].llf)), 1)) if converged else None,
        "group_coefficient": float(fits[1].params[1]),
        "interaction_coefficient": float(fits[2].params[2]),
        "converged": bool(converged),
    }


def analyze(path, config, retest_path=None):
    bank = registry()[(config["instrument"], config["version"])][0]
    domains = config.get("domains", "OCEAN")
    if not domains or set(domains).difference("OCEAN") or len(set(domains)) != len(domains):
        raise ValueError("Select unique Big Five domain codes")
    keyed, frame, flow = ingest(path, bank, config.get("column_map"), domains)
    if len(keyed) < 100:
        raise ValueError("This configured validation run requires at least 100 complete rows")
    seed = config["seed"]
    groups = {d: [i.id for i in bank.items if i.domain == d] for d in domains}
    report = {
        "metadata": flow,
        "config": config,
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scales": {},
    }
    totals = pd.DataFrame({d: keyed[cols].sum(axis=1) for d, cols in groups.items()})
    report["domain_descriptives"] = totals.describe().to_dict()
    report["item_counts"] = {col: keyed[col].value_counts().sort_index().to_dict() for col in keyed}
    references = config.get("reference_columns", [])
    if references:
        criterion = frame[references].apply(pd.to_numeric, errors="coerce")
        report["criterion_correlations"] = (
            pd.concat([totals, criterion.add_prefix("criterion:")], axis=1).corr().to_dict()
        )
        report["criterion_pairwise_n"] = (
            pd.concat([totals, criterion.add_prefix("criterion:")], axis=1)
            .notna()
            .astype(int)
            .T.dot(pd.concat([totals, criterion.add_prefix("criterion:")], axis=1).notna().astype(int))
            .to_dict()
        )
    if retest_path:
        second, other, retest_flow = ingest(retest_path, bank, config.get("column_map"), domains)
        key = config["pairing_column"]
        if (
            frame[key].isna().any()
            or other[key].isna().any()
            or not frame[key].is_unique
            or not other[key].is_unique
        ):
            raise ValueError("Use nonmissing unique pairing identifiers in both files")
        report["retest"] = {"metadata": retest_flow, "pearson": {}}
        for d, cols in groups.items():
            a = pd.Series(totals[d].to_numpy(), index=frame[key])
            b = pd.Series(second[cols].sum(axis=1).to_numpy(), index=other[key])
            pairs = pd.concat([a, b], axis=1, join="inner")
            report["retest"]["pearson"][d] = {
                "r": test_retest(pairs.iloc[:, 0], pairs.iloc[:, 1]),
                "n": len(pairs),
            }
    for d, cols in groups.items():
        x = keyed[cols].to_numpy(dtype=float)
        result = {
            "alpha": alpha(x),
            "corrected_item_total": dict(zip(cols, corrected_item_total(x), strict=True)),
            "split_half": split_half(x),
        }
        if config.get("bootstrap_draws"):
            result["bootstrap_alpha"] = bootstrap(x, alpha, seed=seed, draws=config["bootstrap_draws"])
        if config["track"] == "exploratory":
            result["efa"] = efa(x, config.get("factors_per_domain", 1), seed)
        else:
            fit = gaussian_cfa([x])
            result["cfa"] = fit
            if fit["converged"]:
                result["omega_one_factor"] = omega(fit["loadings"][0], fit["residual_variance"][0])
        if column := config.get("group_column"):
            matched = frame[column].isin(config["groups"]).to_numpy()
            binary = (frame.loc[matched, column] == config["groups"][1]).to_numpy(dtype=int)
            selected = x[matched]
            result["invariance"] = invariance([selected[binary == 0], selected[binary == 1]])
            result["dif"] = {
                col: item_dif(selected[:, i], selected.sum(axis=1) - selected[:, i], binary)
                for i, col in enumerate(cols)
            }
            from statsmodels.stats.multitest import multipletests

            for field in ("uniform_p", "nonuniform_p"):
                tested = [row for row in result["dif"].values() if row[field] is not None]
                if tested:
                    for row, p in zip(
                        tested,
                        multipletests([row[field] for row in tested], method="fdr_bh")[1],
                        strict=True,
                    ):
                        row[field + "_bh_within_domain"] = float(p)
        report["scales"][d] = result
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--retest-csv", type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_bytes())
    if (
        config["track"] not in ("exploratory", "confirmatory")
        or config.get("group_column")
        and len(set(config["groups"])) != 2
    ):
        parser.error("Choose a valid analysis track and exactly two distinct groups if configured")
    out = analyze(args.csv, config, args.retest_csv)
    out["metadata"]["configuration_sha256"] = file_digest(args.config)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(out["metadata"], indent=2))


if __name__ == "__main__":
    main()
