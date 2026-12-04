"""Numerical strategy core shared by replay and the research lab."""

from collections import Counter

import numpy as np
from scipy.special import logsumexp, xlogy

from .cat import Session
from .irt import GRID, LOG_PRIOR, Calibration, information, log_curves, moments

STRATEGIES = ("full", "random", "stratified", "optimized", "fisher", "posterior_information", "persona")


class Pool:
    def __init__(self, items):
        self.items = tuple(items)
        self.ids = {item.id: i for i, item in enumerate(items)}
        self.domains = {d: np.array([i for i, item in enumerate(items) if item.domain == d]) for d in "OCEAN"}
        self.facets = {item.facet for item in items}
        self.logp = np.stack([log_curves(item, GRID) for item in items])
        self.p = np.exp(self.logp)
        self.info = np.stack([information(item, GRID) for item in items])
        self.prior = np.exp(LOG_PRIOR)
        self.expected_entropy = -np.sum(xlogy(self.p, self.p), axis=-1)

    def step(self, weights, index, category):
        log = np.log(np.maximum(weights, 1e-300)) + self.logp[index, :, category - 1]
        return np.exp(log - logsumexp(log))

    def estimates(self, weights):
        return np.array(
            [[*moments(w), *GRID[np.searchsorted(np.cumsum(w), [0.025, 0.975])]] for w in weights.values()]
        )

    def utility(self, strategy, candidates, weights):
        if strategy == "fisher":
            mean = float(weights @ GRID)
            j = int(np.abs(GRID - mean).argmin(axis=0))
            return self.info[candidates, j]
        probabilities = np.einsum("j,ijc->ic", weights, self.p[candidates])
        return (
            -np.sum(xlogy(probabilities, probabilities), axis=-1)
            - self.expected_entropy[candidates] @ weights
        )

    def fixed_indices(self, method, rng, length):
        picks: list[int] = []
        for allowed in self.domains.values():
            if method == "full":
                picks.extend(allowed)
            elif method == "random":
                picks.extend(rng.choice(allowed, size=length, replace=False))
            else:
                rank = (
                    rng.permutation(allowed)
                    if method == "stratified"
                    else allowed[np.argsort(-(self.info[allowed] @ self.prior), kind="stable")]
                )
                chosen: dict[str, int] = {}
                for index in rank:
                    chosen.setdefault(self.items[index].facet, index)
                first = list(chosen.values())
                picks.extend((first + [i for i in rank if i not in first])[:length])
        return picks

    def play(self, ratings, strategy, policy, rng, exposure, fixed_length, *, prior_mean=0, prior_sd=1):
        prior = -0.5 * ((GRID - prior_mean) / prior_sd) ** 2
        prior = np.exp(prior - logsumexp(prior))
        weights = {d: prior.copy() for d in self.domains}
        counts: Counter[str] = Counter()
        facets: Counter[str] = Counter()
        selected: list[int] = []
        seen = set()
        trace: list[dict] = []
        fixed = iter(self.fixed_indices(strategy, rng, fixed_length)) if strategy in STRATEGIES[:4] else None
        while True:
            if fixed is not None:
                chosen = next(fixed, None)
                if chosen is None:
                    break
                utility = None
            else:
                summary = {d: moments(w)[1] for d, w in weights.items()}
                covered = all(facets[f] >= policy.facet_minimum for f in self.facets)
                if covered and all(
                    counts[d] >= policy.min_per_domain and sd <= policy.target_sd for d, sd in summary.items()
                ):
                    return selected, weights, "precision_reached", trace
                if len(selected) >= policy.max_items:
                    return selected, weights, "maximum_length", trace
                available = [
                    j
                    for j, item in enumerate(self.items)
                    if j not in seen
                    and (policy.exposure_limit is None or exposure[item.id] < policy.exposure_limit)
                ]
                if not available:
                    return selected, weights, "pool_exhausted", trace
                deficit = [j for j in available if facets[self.items[j].facet] < policy.facet_minimum]
                available = deficit or available
                minimum = [j for j in available if counts[self.items[j].domain] < policy.min_per_domain]
                available = minimum or available
                domain = max(
                    sorted({self.items[j].domain for j in available}), key=lambda d: (summary[d], -counts[d])
                )
                candidates = np.array([j for j in available if self.items[j].domain == domain])
                utilities = self.utility(strategy, candidates, weights[domain])
                index = max(
                    range(len(candidates)),
                    key=lambda j: (utilities[j], -exposure[self.items[candidates[j]].id]),
                )
                chosen, utility = candidates[index], float(utilities[index])
            item = self.items[chosen]
            before = moments(weights[item.domain])[1]
            weights[item.domain] = self.step(weights[item.domain], chosen, ratings[chosen])
            mean, after = moments(weights[item.domain])
            selected.append(chosen)
            seen.add(chosen)
            counts[item.domain] += 1
            facets[item.facet] += 1
            exposure[item.id] += 1
            trace.append({"item": item.id, "mean": mean, "sd": after, "prior_sd": before, "utility": utility})
        return selected, weights, "fixed_length", trace


def legacy(pool, ratings, policy, exposure):
    calibration = Calibration("benchmark", "synthetic", "0" * 64, pool.items)
    session = Session(calibration, policy, dict(exposure))
    while True:
        selection, reason = session.next()
        if selection is None:
            exposure.update(pool.items[j].id for j in map(pool.ids.__getitem__, session.seen))
            return [pool.ids[row["item"]] for row in session.trace], session.weights, reason, session.trace
        session.submit(selection["item"], int(ratings[pool.ids[selection["item"]]]))


def generate_rows(pool, rng, count):
    for _ in range(count):
        theta = rng.normal(size=5)
        reading = dict(zip(pool.domains, theta, strict=True))
        draws = rng.random(len(pool.items))
        probabilities = np.stack([np.exp(log_curves(item, reading[item.domain])) for item in pool.items])
        ratings = 1 + (draws[:, None] > probabilities.cumsum(axis=1)[:, :-1]).sum(axis=1)
        yield ratings, theta
