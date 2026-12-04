import json
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from app.psychometrics.instrument import Instrument, registry
from app.psychometrics.scoring import keyed, score

BANK = registry()[("ipip-neo-120", "1.0.0")][0]


@pytest.mark.parametrize("keyed_value,expected", [(1, 0), (3, 50), (5, 100)])
@pytest.mark.parametrize("name", ["ipip-neo-120", "ipip-neo-300"])
def test_extremes_and_midpoint(name, keyed_value, expected):
    bank = registry()[(name, "1.0.0")][0]
    entries = [(item.id, keyed(item, keyed_value)) for item in bank.items]
    result = score(bank, entries)
    assert result.complete and len(result.facets) == 30 and len(result.domains) == 5
    assert all(
        s.normalized_scale_score == expected for s in (*result.facets.values(), *result.domains.values())
    )
    assert result.population_percentiles is None and result.measurement_uncertainty is None


def test_key_and_regeneration():
    item = next(item for item in BANK.items if item.wording == "Am not easily annoyed.")
    assert item.direction == -1 and item.facet == "N2" and keyed(item, 1) == 5
    root = Path(__file__).resolve().parents[2]
    subprocess.run([sys.executable, str(root / "scripts/import_ipip.py"), "--check"], check=True)
    schema = json.loads((root / "datasets/item-bank.schema.json").read_bytes())
    assert schema == Instrument.model_json_schema()


@pytest.mark.parametrize("bad", [True, False, 0, 6, "3", 3.0, None, 10**50, {"value": 3}])
def test_invalid(bad):
    with pytest.raises(ValueError):
        score(BANK, [(BANK.items[0].id, bad)])


def test_duplicate_unknown_and_missing():
    item_id = BANK.items[0].id
    with pytest.raises(ValueError, match="Duplicate"):
        score(BANK, [(item_id, 3), (item_id, 3)])
    with pytest.raises(ValueError, match="Unknown"):
        score(BANK, [("__proto__", 3)])
    individual = score(BANK, [(item_id, 3)])
    assert not individual.complete and individual.answered == 1
    assert all(s.raw_score is None for s in individual.domains.values())


@given(st.lists(st.integers(1, 5), min_size=120, max_size=120))
@settings(max_examples=35)
def test_keyed_complements_and_order(values):
    pairs = list(zip((item.id for item in BANK.items), values, strict=True))
    result = score(BANK, pairs)
    assert result == score(BANK, reversed(pairs))
    inverse = score(BANK, ((item, 6 - value) for item, value in pairs))
    for name, s in result.domains.items():
        complement = inverse.domains[name].normalized_scale_score
        assert s.normalized_scale_score is not None and complement is not None
        assert s.normalized_scale_score + complement == pytest.approx(100)
