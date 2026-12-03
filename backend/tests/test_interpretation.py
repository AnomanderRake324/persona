from app.psychometrics.interpretation import build_interpretation


def test_interpretation_traces_evidence_and_leaves_flat_profile_unclassified():
    result = {
        "domains": {code: {"normalized_scale_score": 50} for code in "OCEAN"},
        "facets": {"E2": {"normalized_scale_score": 50}, "E3": {"normalized_scale_score": 50}},
    }
    report = build_interpretation(result)
    assert not report["relative_profile"] and not report["patterns"]
    assert report["archetype"] == "unclassified" and len(report["facets"]) == 30
    result["facets"]["E2"]["normalized_scale_score"] = 25
    result["facets"]["E3"]["normalized_scale_score"] = 75
    report = build_interpretation(result)
    assert report["patterns"][0]["evidence"] == [
        {"code": "E3", "position": 75},
        {"code": "E2", "position": 25},
    ]
    assert result["facets"]["E2"]["normalized_scale_score"] == 25
