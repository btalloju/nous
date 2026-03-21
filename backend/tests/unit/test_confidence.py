from app.rag.confidence import get_confidence_tier, HIGH_CONFIDENCE, MED_CONFIDENCE


def test_existing_tiers():
    assert get_confidence_tier(0.90) == "high"
    assert get_confidence_tier(0.82) == "high"
    assert get_confidence_tier(0.75) == "medium"
    assert get_confidence_tier(0.65) == "medium"
    assert get_confidence_tier(0.64) == "low"
    assert get_confidence_tier(0.0) == "low"


def test_boundary_high_confidence():
    assert get_confidence_tier(HIGH_CONFIDENCE) == "high"
    assert get_confidence_tier(HIGH_CONFIDENCE - 0.0001) == "medium"


def test_boundary_med_confidence():
    assert get_confidence_tier(MED_CONFIDENCE) == "medium"
    assert get_confidence_tier(MED_CONFIDENCE - 0.0001) == "low"


def test_edge_cases():
    assert get_confidence_tier(1.0) == "high"
    assert get_confidence_tier(0.0) == "low"
