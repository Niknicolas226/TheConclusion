from app.schemas.models import Criterion

WEIGHTS = {
    "problem_severity": 0.25,
    "existing_alternatives": 0.20,
    "build_effort": 0.20,
    "adoption_path": 0.20,
    "sustainability": 0.15,
}
BAND_POINTS = {"low": 25, "medium": 60, "high": 90}


def rough_score(criteria: dict[str, Criterion]) -> int:
    # A small secondary indicator only. It is NOT a probability of success.
    total = 0.0
    for key, weight in WEIGHTS.items():
        total += weight * BAND_POINTS[criteria[key].band]
    return round(total)
