import json

import pytest

from research.cat import Policy, Session
from research.simulation import synthetic_bank


def test_maximum_length_reports_precision_when_both_conditions_hold():
    session = Session(synthetic_bank(718), Policy(max_items=30, target_sd=0.95))
    for _ in range(30):
        proposal, reason = session.next()
        assert proposal and reason is None
        session.submit(proposal["item"], 3)
    assert session.next() == (None, "precision_reached")


def test_restored_trace_rejects_nonfinite_values(tmp_path):
    session = Session(synthetic_bank(718))
    proposal, _ = session.next()
    assert proposal
    session.submit(proposal["item"], 3)
    destination = tmp_path / "trace.json"
    session.save(destination)
    payload = json.loads(destination.read_bytes())
    payload["trace"][0]["posterior_sd"] = float("nan")
    destination.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="trace"):
        Session.restore(destination)
