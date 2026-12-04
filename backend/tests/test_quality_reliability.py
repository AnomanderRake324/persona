import numpy as np
import pytest
from scipy.stats import linregress

from app.psychometrics.instrument import registry
from app.psychometrics.quality import describe_quality
from app.psychometrics.reliability import (
    alpha,
    bootstrap,
    corrected_item_total,
    omega,
    split_half,
)
from app.psychometrics.reliability import (
    test_retest as retest,
)


def test_response_patterns():
    bank = registry()[("ipip-neo-120", "1.0.0")][0]
    answers = {item.id: 5 for item in bank.items[:30]}
    quality = describe_quality(bank, answers, dict.fromkeys(answers, 100))
    assert {"long_string", "dominant_option", "missing_run", "short_recorded_intervals"} <= set(
        quality["flags"]
    )
    assert quality["longest_same_option_run"] == 30 and quality["missing"] == 90
    alternating = {item.id: 1 + i % 2 for i, item in enumerate(bank.items)}
    assert "alternating_pattern" in describe_quality(bank, alternating, {})["flags"]


def test_independent_covariance_and_regression_calculations():
    rng = np.random.default_rng(93)
    x = rng.normal(size=(100, 4)) + rng.normal(size=(100, 1))
    covariance = np.cov(x.T)
    assert alpha(x) == pytest.approx(4 / 3 * (covariance.sum() - np.trace(covariance)) / covariance.sum())
    r = linregress(x[:, 0] + x[:, 2], x[:, 1] + x[:, 3]).rvalue
    assert split_half(x) == pytest.approx(2 / (1 + 1 / r))
    assert retest(x[:, 0], x[:, 1]) == pytest.approx(linregress(x[:, 0], x[:, 1]).rvalue)
    assert corrected_item_total(x)[1] == pytest.approx(
        linregress(x[:, 1], x[:, [0, 2, 3]].sum(axis=1)).rvalue
    )
    assert omega([0.8, 0.8], [0.36, 0.36]) == pytest.approx(0.7804878048780488)
    assert bootstrap(x, alpha, seed=2, draws=100) == bootstrap(x, alpha, seed=2, draws=100)
    with pytest.raises(ValueError):
        alpha(np.ones((5, 2)))
