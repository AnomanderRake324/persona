"""Aggregate-only research lab fixtures, curves and synthetic CAT replay."""

import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
from fastapi import HTTPException
from pydantic import Field

from .psychometrics.research.adaptive_core import Pool, generate_rows
from .psychometrics.research.cat import Policy
from .psychometrics.research.irt import GRID, ItemParameters, conditional_se, curves, information
from .psychometrics.research.simulation import synthetic_bank
from .schemas import Input

RESULTS = Path(__file__).resolve().parents[2] / "research" / "results" / "v02"
Domain = Literal["O", "C", "E", "A", "N"]
Artifact = Literal["synthetic", "empirical"]


class SimulationRequest(Input):
    seed: Annotated[int, Field(ge=0, le=1000000)] = 718
    minimum_per_domain: Annotated[int, Field(ge=2, le=12)] = 6
    maximum_items: Annotated[int, Field(ge=10, le=100)] = 50
    precision: Annotated[float, Field(ge=0.2, le=0.9)] = 0.55
    facet_coverage: bool = True
    exposure: Annotated[int, Field(ge=1, le=6)] = 4
    cohort: Annotated[int, Field(ge=1, le=6)] = 3
    prior_mean: Annotated[float, Field(ge=-1, le=1)] = 0
    prior_sd: Annotated[float, Field(ge=0.5, le=1.5)] = 1
    strategy: Literal["fisher", "posterior_information"] = "posterior_information"


@lru_cache(maxsize=12)
def source(kind: Artifact, domain: Domain) -> tuple[list[ItemParameters], dict]:
    if kind == "synthetic":
        bank = synthetic_bank(718)
        return [item for item in bank.items if item.domain == domain], {
            "version": bank.version,
            "provenance": "synthetic",
        }
    path = RESULTS / f"grm-{domain}.json"
    if not path.is_file():
        raise HTTPException(404, "Empirical research artifact unavailable")
    raw = json.loads(path.read_bytes())
    if not raw["convergence"]["converged"]:
        raise HTTPException(404, "Calibration did not converge")
    return [ItemParameters(**{**item, "thresholds": tuple(item["thresholds"])}) for item in raw["items"]], {
        "version": raw["version"],
        "provenance": raw["provenance"],
        "scope": raw["scope"],
        "iterations": raw["convergence"]["iterations"],
        "fit_n": raw["fit_n"],
    }


def get_curves(kind: Artifact, domain: Domain, item_id: str | None, response: int) -> dict:
    items, details = source(kind, domain)
    item = next((x for x in items if x.id == item_id), None) if item_id else items[0]
    if item is None:
        raise HTTPException(404, "Item not in this artifact")
    from .psychometrics.research.irt import posterior

    theta = GRID[::2]
    categories = curves(item, theta)
    stats = information(item, theta)
    sem = conditional_se(items, theta)
    mass = posterior([item], [response])[::2]
    test_information = sum(information(question, theta) for question in items)
    prior = posterior([], [])[::2]
    return {
        "artifact": details,
        "items": [x.id for x in items],
        "item": item.id,
        "discrimination": item.discrimination,
        "thresholds": item.thresholds,
        "uncertainty_available": False,
        "curves": [
            {
                "theta": float(x),
                **{f"p{k + 1}": float(p) for k, p in enumerate(row)},
                "item_information": float(info),
                "conditional_se": float(error),
                "test_information": float(total),
                "posterior": float(post),
                "prior": float(base),
            }
            for x, row, info, error, total, post, base in zip(
                theta, categories, stats, sem, test_information, mass, prior, strict=True
            )
        ],
    }


def run_simulation(body: SimulationRequest) -> dict:
    minimum = max(body.minimum_per_domain, 6) if body.facet_coverage else body.minimum_per_domain
    if body.maximum_items < minimum * 5:
        raise HTTPException(422, "Maximum length cannot satisfy content constraints")
    policy = Policy(
        min_per_domain=minimum,
        max_items=body.maximum_items,
        target_sd=body.precision,
        facet_minimum=int(body.facet_coverage),
        exposure_limit=body.exposure,
    )
    pool = Pool(synthetic_bank(body.seed).items)
    rng = np.random.default_rng(body.seed)
    exposure: Counter[str] = Counter()
    results = []

    for ratings, _ in generate_rows(pool, rng, body.cohort):
        chosen, weights, reason, trace = pool.play(
            ratings,
            body.strategy,
            policy,
            rng,
            exposure,
            8,
            prior_mean=body.prior_mean,
            prior_sd=body.prior_sd,
        )
        results.append(
            {
                "length": len(chosen),
                "reason": reason,
                "facet_coverage": len({pool.items[j].facet for j in chosen}),
                "trace": trace,
                "posterior": dict(zip(pool.domains, pool.estimates(weights).tolist(), strict=True)),
            }
        )
    return {
        "provenance": "synthetic",
        "seed": body.seed,
        "strategy": body.strategy,
        "sessions": results,
        "exposure": dict(exposure),
        "criteria": body.model_dump(),
    }


@lru_cache(maxsize=1)
def benchmarks():
    reports = {}
    for name in ("adaptive-synthetic", "adaptive-empirical", "profile-models"):
        path = RESULTS / f"{name}.json"
        if path.is_file():
            raw = json.loads(path.read_bytes())
            if "summary" in raw:
                reports[name] = {
                    "summary": raw["summary"],
                    "seeds": len(raw["seeds"]),
                    "reference": raw["reference"],
                }
            elif name == "profile-models":
                reports[name] = {
                    "hierarchy": raw["hierarchy"],
                    "profiles": raw["profiles"],
                    "independent_cohort_replication": raw["independent_cohort_replication"],
                }
    reports["calibration"] = {}
    for code in "OCEAN":
        file = RESULTS / f"grm-{code}.json"
        if file.is_file():
            raw = json.loads(file.read_bytes())
            reports["calibration"][code] = {
                k: raw[k] for k in ("scope", "fit_n", "convergence", "diagnostics")
            }
    return reports
