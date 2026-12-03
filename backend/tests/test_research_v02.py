import json
from pathlib import Path

import numpy as np
import pytest
from app.ai_budget import BudgetUsage, reserve_budget
from app.config import Settings
from app.lab import SimulationRequest, get_curves, run_simulation
from app.psychometrics.adaptations import adaptation_for
from app.psychometrics.instrument import registry
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from research.empirical import partitions


@pytest.mark.parametrize("language", ["ru", "kk"])
def test_complete_translation_keeps_original_ids(language):
    for bank, digest in registry().values():
        overlay, pinned = adaptation_for(bank, digest, language)
        assert len(pinned) == 64 and overlay["status"] == "draft"
        assert len(overlay["items"]) == len(bank.items) and all(overlay["items"].values())
        assert set(overlay["items"]) == {item.id for item in bank.items}
        assert bank.items[0].wording != overlay["items"][bank.items[0].id]


def test_research_simulation_bounded_and_reproducible():
    body = SimulationRequest(cohort=1, maximum_items=30)
    first = run_simulation(body)
    assert first == run_simulation(body)
    assert first["sessions"][0]["facet_coverage"] == 30
    assert len(first["sessions"][0]["trace"]) == 30
    assert first["provenance"] == "synthetic"
    with pytest.raises(HTTPException):
        run_simulation(SimulationRequest(cohort=1, maximum_items=20))


def test_curves_are_normalized_and_use_distinct_research_provenance():
    report = get_curves("synthetic", "O", None, 4)
    assert report["artifact"]["provenance"] == "synthetic"
    for row in report["curves"]:
        assert pytest.approx(sum(row[f"p{i}"] for i in range(1, 6))) == 1
        assert row["conditional_se"] > 0


def test_partitions_are_disjoint_exhaustive_and_repeatable():
    protocol = json.loads((Path(__file__).parents[2] / "research/config/v02-protocol.json").read_bytes())
    groups = partitions(100, protocol)
    assert len(set(np.concatenate(list(groups.values())))) == 100
    assert np.array_equal(groups["held_out"], partitions(100, protocol)["held_out"])


def test_global_budget_rolls_back_failed_owner_reservation(monkeypatch):
    monkeypatch.setenv("PERSONA_AI_DAILY_REQUESTS", "2")
    monkeypatch.setenv("PERSONA_AI_OWNER_REQUESTS", "1")
    engine = create_engine("sqlite://")
    BudgetUsage.__table__.create(engine)
    with Session(engine) as db:
        reserve_budget(db, "first", 10)
        db.commit()
        with pytest.raises(HTTPException):
            reserve_budget(db, "first", 10)
        db.rollback()
        reserve_budget(db, "second", 10)
        db.commit()
        with pytest.raises(HTTPException):
            reserve_budget(db, "third", 10)


def test_production_rejects_development_password():
    with pytest.raises(ValueError):
        Settings(
            database_url="postgresql+psycopg://persona:persona-local-only@postgres/persona",
            origin="https://persona.example",
            secure_cookie=True,
            environment="production",
        )
