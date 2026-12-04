from dataclasses import replace

import numpy as np
import pytest

from research.cat import Policy, Session
from research.irt import GRID, ItemParameters, curves, information, moments, posterior
from research.simulation import synthetic_bank


def test_probability_stability_and_information():
    item = ItemParameters("a", "O1", 1.5, (-1.2, -0.2, 0.4, 1.6))
    ratings = curves(item, [-1000, 0, 1000])
    assert np.isfinite(ratings).all() and (ratings >= 0).all()
    assert ratings.sum(axis=1) == pytest.approx(1)
    x = np.array([-1.0, 0, 1.0])
    finite_diff = (curves(item, x + 1e-5) - curves(item, x - 1e-5)) / 2e-5
    assert information(item, x) == pytest.approx(np.sum(finite_diff**2 / curves(item, x), axis=1), rel=1e-6)
    assert moments(posterior([], []))[0] == pytest.approx(0, abs=1e-12)
    assert float(posterior([item], [5]) @ GRID) > 0
    with pytest.raises(ValueError):
        replace(item, thresholds=(0, 0, 1, 2))


def test_adaptive_constraints_stop_and_replay(tmp_path):
    bank = synthetic_bank(15)
    excluded = bank.items[0].id
    s = Session(bank, Policy(target_sd=0.99, max_items=35, exposure_limit=1), {excluded: 1})
    item, _ = s.next()
    assert item is not None
    with pytest.raises(ValueError):
        s.submit("not-the-selected-item", 3)
    reason = None
    while item:
        s.submit(item["item"], 3)
        item, reason = s.next()
    assert reason == "precision_reached" and len(s.trace) == 30 and len(s.by_facet) == 30
    assert excluded not in s.seen and max(s.exposure.values()) == 1
    target = tmp_path / "session.json"
    s.save(target)
    assert Session.restore(target).trace == s.trace
    assert Session.restore(target).next() == (None, "precision_reached")
