"""Cohort-level reliability utilities for complete, pre-keyed matrices."""

from collections.abc import Callable

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.stats import pearsonr


def matrix(values: ArrayLike) -> NDArray[np.float64]:
    x = np.asarray(values, dtype=np.float64)
    if x.ndim != 2 or min(x.shape) < 2 or not np.isfinite(x).all():
        raise ValueError("Expected a finite participant-by-item matrix")
    return x


def alpha(values: ArrayLike) -> float:
    x = matrix(values)
    n = x.shape[1]
    total = x.sum(axis=1).var(ddof=1)
    if total <= 0:
        raise ValueError("Total-score variance is zero")
    return float(n / (n - 1) * (1 - x.var(axis=0, ddof=1).sum() / total))


def omega(loadings: ArrayLike, residual_variances: ArrayLike) -> float:
    """Omega total for a unit-variance congeneric factor with uncorrelated errors."""
    loads, errors = np.asarray(loadings, float), np.asarray(residual_variances, float)
    if (
        loads.ndim != 1
        or loads.size < 2
        or loads.shape != errors.shape
        or not np.isfinite(loads).all()
        or not np.isfinite(errors).all()
        or (errors < 0).any()
    ):
        raise ValueError("Expected fitted loadings and nonnegative residual variances")
    common = loads.sum() ** 2
    denominator = common + errors.sum()
    if denominator <= 0:
        raise ValueError("Total-score variance is zero")
    return float(common / denominator)


def correlation(first: ArrayLike, second: ArrayLike) -> float:
    a, b = np.asarray(first, float), np.asarray(second, float)
    if a.shape != b.shape or a.ndim != 1 or len(a) < 3 or (np.ptp(a) == 0 or np.ptp(b) == 0):
        raise ValueError("Expected at least three paired, varying observations")
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Expected complete paired observations")
    return float(pearsonr(a, b).statistic)


def corrected_item_total(values: ArrayLike) -> list[float | None]:
    x = matrix(values)
    total = x.sum(axis=1)
    result: list[float | None] = []
    for item in x.T:
        try:
            result.append(correlation(item, total - item))
        except ValueError:
            result.append(None)
    return result


def split_half(values: ArrayLike) -> float:
    x = matrix(values)
    if x.shape[1] % 2:
        raise ValueError("Equal-size halves are required")
    r = correlation(x[:, ::2].sum(axis=1), x[:, 1::2].sum(axis=1))
    if r <= -1 + 1e-12:
        raise ValueError("Spearman-Brown correction is undefined")
    return 2 * r / (1 + r)


def test_retest(first: ArrayLike, second: ArrayLike) -> float:
    return correlation(first, second)


def bootstrap(
    values: ArrayLike,
    statistic: Callable[[ArrayLike], float],
    *,
    seed: int,
    draws: int = 1000,
    level: float = 0.95,
) -> dict[str, float | int]:
    x = matrix(values)
    if draws < 100 or not 0 < level < 1:
        raise ValueError("Invalid bootstrap configuration")
    rng = np.random.default_rng(seed)
    estimates = []
    for _ in range(draws):
        try:
            estimate = statistic(x[rng.integers(0, len(x), len(x))])
        except ValueError:
            continue
        if np.isfinite(estimate):
            estimates.append(estimate)
    if len(estimates) < 0.9 * draws:
        raise ValueError("Too many undefined bootstrap estimates")
    tail = (1 - level) / 2
    low, high = np.quantile(estimates, (tail, 1 - tail))
    return {
        "estimate": statistic(x),
        "low": float(low),
        "high": float(high),
        "usable_draws": len(estimates),
        "draws": draws,
        "seed": seed,
        "level": level,
    }
