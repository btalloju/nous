HIGH_CONFIDENCE = 0.82
MED_CONFIDENCE = 0.65


def get_confidence_tier(score: float) -> str:
    if score >= HIGH_CONFIDENCE:
        return "high"
    elif score >= MED_CONFIDENCE:
        return "medium"
    return "low"
