import numpy as np
import pandas as pd
import pytest
from research.validation import efa, gaussian_cfa, ingest, invariance, item_dif
from scipy.special import expit

from app.psychometrics.instrument import registry


def test_ingestion_applies_key_before_cohort_analysis(tmp_path):
    bank = registry()[("ipip-neo-120", "1.0.0")][0]
    csv = tmp_path / "synthetic-fixture.csv"
    rows = [{item.id: 1 for item in bank.items}, {item.id: 5 for item in bank.items}]
    rows.append({**rows[0], bank.items[0].id: 0})
    pd.DataFrame(rows).to_csv(csv, index=False)
    data, _, trace = ingest(csv, bank, None)
    assert trace["valid_complete_rows"] == 2 and trace["excluded_rows"] == 1
    reversed_item = next(i for i in bank.items if i.direction == -1)
    assert data[reversed_item.id].tolist() == [5, 1]
    assert data[bank.items[0].id].tolist() == [1, 5]
    only = {item.id: item.id for item in bank.items if item.domain == "C"}
    selected, _, _ = ingest(csv, bank, only, "C")
    assert selected.shape == (3, 24)
    assert set(selected.columns) == set(only)


def test_cohort_models_on_explicit_synthetic_inputs():
    rng = np.random.default_rng(878)

    def sample(n, shift):
        return (
            3
            + rng.normal(size=(n, 1)) * np.array([0.7, 0.8, 0.7, 0.85])
            + rng.normal(size=(n, 4)) * 0.6
            + shift
        )

    g0, g1 = sample(250, 0), sample(200, 0.15)
    fit = gaussian_cfa([g0])
    assert fit["converged"] and fit["df"] == 2
    assert np.array(fit["loadings"]).min() > 0.5
    fits = invariance([g0, g1])
    assert all(model["converged"] for model in fits["fits"])
    assert [model["df"] for model in fits["nested_comparisons"]] == [4, 3]
    assert len(efa(g0, 1, 878)["loadings"]) == 4
    groups = np.r_[np.zeros(300, dtype=int), np.ones(300, dtype=int)]
    rest = rng.normal(size=len(groups))
    z = rest + groups * 1.3
    p = expit(np.array([-1.2, -0.4, 0.3, 1.2])[None, :] - z[:, None])
    y = 1 + np.sum(rng.random(len(z))[:, None] > p, axis=1)
    dif = item_dif(y, rest, groups)
    assert dif["converged"] and dif["uniform_p"] < 0.001 and dif["group_coefficient"] > 0
    with pytest.raises(ValueError):
        gaussian_cfa([np.ones((10, 4))])
