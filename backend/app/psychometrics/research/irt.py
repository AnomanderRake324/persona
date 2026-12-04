"""Experimental unidimensional logistic graded response model."""

import json
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Literal

import numpy as np
from numpy.typing import ArrayLike
from scipy.optimize import minimize
from scipy.special import expit, log_expit, logsumexp

GRID = np.linspace(-6, 6, 121)
LOG_PRIOR = -(GRID**2) / 2
LOG_PRIOR -= logsumexp(LOG_PRIOR)
MODEL_VERSION = "grm-logistic-v1"


@dataclass(frozen=True)
class ItemParameters:
    id: str
    facet: str
    discrimination: float
    thresholds: tuple[float, float, float, float]

    def __post_init__(self):
        b = np.asarray(self.thresholds, dtype=float)
        if (
            not self.id
            or len(self.facet) != 2
            or self.facet[0] not in "OCEAN"
            or self.facet[1] not in "123456"
            or b.shape != (4,)
            or not np.isfinite(b).all()
            or (np.diff(b) <= 0).any()
            or not np.isfinite(self.discrimination)
            or self.discrimination <= 0
        ):
            raise ValueError("Discrimination must be positive and thresholds finite and strictly ordered")

    @property
    def domain(self):
        return self.facet[0]


def log_curves(item: ItemParameters, theta: ArrayLike):
    a = item.discrimination
    b = np.asarray(item.thresholds)
    z = a * (np.asarray(theta, dtype=float)[..., None] - b)
    middle = log_expit(z[..., :-1]) + log_expit(-z[..., 1:]) + np.log(-np.expm1(-a * np.diff(b)))
    return np.concatenate((log_expit(-z[..., :1]), middle, log_expit(z[..., -1:])), axis=-1)


def curves(item: ItemParameters, theta: ArrayLike):
    return np.exp(log_curves(item, theta))


def information(item: ItemParameters, theta: ArrayLike):
    a = item.discrimination
    z = a * (np.asarray(theta, dtype=float)[..., None] - np.asarray(item.thresholds))
    slopes = np.concatenate(
        (-expit(z[..., :1]), expit(-z[..., :-1]) - expit(z[..., 1:]), expit(-z[..., -1:])), axis=-1
    )
    return np.sum(curves(item, theta) * (a * slopes) ** 2, axis=-1)


def test_information(items: list[ItemParameters], theta: ArrayLike):
    return sum((information(item, theta) for item in items), np.zeros_like(theta, dtype=float))


def conditional_se(items: list[ItemParameters], theta: ArrayLike):
    info = test_information(items, theta)
    safe = np.where(info > 0, info, np.inf)
    return np.where(info > 0, 1 / np.sqrt(safe), np.inf)


def posterior(items: list[ItemParameters], ratings: list[int]):
    if len(items) != len(ratings) or any(type(r) is not int or not 1 <= r <= 5 for r in ratings):
        raise ValueError("Ratings must match items and lie in 1..5")
    if len({item.domain for item in items}) > 1 or len({item.id for item in items}) != len(items):
        raise ValueError("One domain and unique item identifiers are required")
    log_mass = LOG_PRIOR.copy()
    for item, rating in zip(items, ratings, strict=True):
        log_mass += log_curves(item, GRID)[:, rating - 1]
    return np.exp(log_mass - logsumexp(log_mass))


def moments(weights):
    mean = float(weights @ GRID)
    return mean, float(np.sqrt(weights @ (GRID - mean) ** 2))


@dataclass(frozen=True)
class Calibration:
    version: str
    provenance: Literal["synthetic", "empirical-research"]
    source_sha256: str
    items: tuple[ItemParameters, ...]
    model: str = MODEL_VERSION

    def __post_init__(self):
        if (
            not self.version
            or self.model != MODEL_VERSION
            or self.provenance not in ("synthetic", "empirical-research")
            or len(self.source_sha256) != 64
            or any(c not in "0123456789abcdef" for c in self.source_sha256)
            or not self.items
            or len({i.id for i in self.items}) != len(self.items)
        ):
            raise ValueError("Invalid calibration artifact")

    @classmethod
    def read(cls, path: Path) -> "Calibration":
        buf = json.loads(path.read_bytes())
        items = tuple(
            ItemParameters(**{**item, "thresholds": tuple(item["thresholds"])}) for item in buf.pop("items")
        )
        return cls(**buf, items=items)


def calibrate(values: ArrayLike, ids: list[tuple[str, str]], *, max_iter: int = 100, tol: float = 1e-6):
    """Normal-prior marginal maximum likelihood via an EM grid; fit one domain at a time."""
    y = np.asarray(values)
    if (
        y.ndim != 2
        or y.shape[0] < 25
        or y.shape[1] != len(ids)
        or len(ids) < 3
        or not np.issubdtype(y.dtype, np.integer)
        or (y < 1).any()
        or (y > 5).any()
        or len({facet[0] for _, facet in ids}) != 1
    ):
        raise ValueError("Expected complete keyed integer data for a single domain")
    if any(len(np.unique(column)) != 5 for column in y.T) or max_iter < 1 or not 0 < tol < 1:
        raise ValueError("Require all categories in each item and a valid optimizer configuration")
    counts = np.eye(5)[y - 1]
    parameters = [ItemParameters(i, facet, 1.0, (-1.4, -0.4, 0.4, 1.4)) for i, facet in ids]

    def step(items):
        log_prob = np.stack([log_curves(item, GRID) for item in items])
        joint = np.einsum("nmc,mgc->ng", counts, log_prob, optimize=True) + LOG_PRIOR
        margin = logsumexp(joint, axis=1)
        return float(margin.sum()), np.exp(joint - margin[:, None])

    def item_from(value, old):
        bounds = np.r_[value[1], value[1] + np.cumsum(np.exp(value[2:]))]
        return ItemParameters(old.id, old.facet, float(np.exp(value[0])), tuple(bounds))

    previous, post = step(parameters)
    trace = [previous]
    failures = 0
    converged = False
    for _ in range(max_iter):
        expected = np.einsum("ng,nmc->mgc", post, counts, optimize=True)
        for i, old in enumerate(parameters):
            initial = [np.log(old.discrimination), old.thresholds[0], *np.log(np.diff(old.thresholds))]
            fit = minimize(
                lambda v, target=expected[i], key=old: (
                    -float(np.sum(target * log_curves(item_from(v, key), GRID)))
                ),
                initial,
                method="L-BFGS-B",
                bounds=[(-2.3, 1.8), (-5, 5)] + [(-3, 1.5)] * 3,
            )
            if fit.success:
                parameters[i] = item_from(fit.x, old)
            else:
                failures += 1
        current, post = step(parameters)
        trace.append(current)
        if current < previous - 1e-6:
            raise RuntimeError("EM objective decreased")
        if abs(current - previous) <= tol * (1 + abs(previous)):
            converged = True
            break
        previous = current
    return parameters, {
        "converged": converged and failures == 0,
        "m_step_failures": failures,
        "iterations": len(trace) - 1,
        "log_likelihood": trace,
    }


def file_digest(path: Path) -> str:
    with path.open("rb") as source:
        return sha256(source.read()).hexdigest()
